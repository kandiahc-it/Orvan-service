import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from core.auth import get_current_tenant_id, get_current_user, require_roles
from database.connection import db
from models.schemas import TenantResponse, TenantUpdateRequest

router = APIRouter(prefix="/tenants", tags=["Tenants Management"])

@router.get("/current", response_model=TenantResponse)
def get_current_tenant(tenant_id: str = Depends(get_current_tenant_id)):
    """Retrieve details of the active authenticated tenant."""
    row = db.fetch_one(
        "SELECT id, business_name, plan_tier, status, created_at FROM tenants WHERE id = ?;",
        (tenant_id,)
    )
    return TenantResponse(
        id=row["id"],
        business_name=row["business_name"],
        plan_tier=row["plan_tier"],
        status=row["status"],
        created_at=str(row["created_at"]) if row.get("created_at") else None
    )

@router.put("/current", response_model=TenantResponse)
def update_current_tenant(
    payload: TenantUpdateRequest,
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(require_roles(["owner", "admin"]))
):
    """Update organization name or subscription plan tier for the active tenant."""
    update_data = payload.model_dump(exclude_unset=True)
    if not update_data:
        return get_current_tenant(tenant_id)

    fields = []
    values = []
    if "business_name" in update_data and update_data["business_name"] is not None:
        clean_business = update_data["business_name"].strip()
        if len(clean_business) < 2:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Business name must be at least 2 characters.")
        fields.append("business_name = ?")
        values.append(clean_business)
    if "plan_tier" in update_data and update_data["plan_tier"] is not None:
        fields.append("plan_tier = ?")
        values.append(update_data["plan_tier"])

    if not fields:
        return get_current_tenant(tenant_id)

    values.append(tenant_id)
    db.execute(
        f"UPDATE tenants SET {', '.join(fields)} WHERE id = ?;",
        tuple(values)
    )

    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'update', 'tenant_settings', ?);
        """,
        (f"aud_{uuid.uuid4().hex[:12]}", tenant_id, user["id"], json.dumps(update_data))
    )

    return get_current_tenant(tenant_id)

@router.get("/stats")
def get_tenant_dashboard_stats(
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(get_current_user)
):
    """
    Returns high-level platform stats scoped exclusively to the tenant:
    - documents count
    - chunks count
    - conversations count
    - pending human escalations
    - knowledge gaps count
    """
    doc_count = db.fetch_one(
        "SELECT COUNT(*) as count FROM documents WHERE tenant_id = ?;", 
        (tenant_id,)
    )["count"]

    chunk_count = db.fetch_one(
        "SELECT COUNT(*) as count FROM document_chunks WHERE tenant_id = ?;", 
        (tenant_id,)
    )["count"]

    conv_count = db.fetch_one(
        "SELECT COUNT(*) as count FROM conversations WHERE tenant_id = ?;", 
        (tenant_id,)
    )["count"]

    pending_human = db.fetch_one(
        "SELECT COUNT(*) as count FROM conversations WHERE tenant_id = ? AND session_status = 'pending_human';", 
        (tenant_id,)
    )["count"]

    knowledge_gaps = db.fetch_one(
        "SELECT COUNT(*) as count FROM knowledge_feedback WHERE tenant_id = ? AND assigned_status = 'backlog';", 
        (tenant_id,)
    )["count"]

    return {
        "tenant_id": tenant_id,
        "plan_tier": user.get("plan_tier"),
        "metrics": {
            "documents_indexed": doc_count,
            "vector_chunks": chunk_count,
            "total_conversations": conv_count,
            "pending_human_escalations": pending_human,
            "unresolved_knowledge_gaps": knowledge_gaps
        }
    }
