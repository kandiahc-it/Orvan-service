import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from core.auth import get_current_tenant_id, get_current_user
from database.connection import db
from models.schemas import AIEmployeeResponse, AIEmployeeUpdate

router = APIRouter(prefix="/ai-employee", tags=["AI Employee Identity & Configuration"])

@router.get("", response_model=AIEmployeeResponse)
def get_ai_employee(tenant_id: str = Depends(get_current_tenant_id)):
    """Retrieve the AI Employee profile for the authenticated tenant."""
    emp = db.fetch_one(
        """
        SELECT id, tenant_id, name, role_title, avatar_url, greeting_message,
               personality_style, tone_balance, response_depth, empathy_level,
               emoji_policy, brand_voice_prompt, widget_color_hex, is_active, created_at
        FROM ai_employees
        WHERE tenant_id = ?
        LIMIT 1;
        """,
        (tenant_id,)
    )
    if not emp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI employee profile not found for this tenant."
        )

    return AIEmployeeResponse(
        id=emp["id"],
        tenant_id=emp["tenant_id"],
        name=emp["name"],
        role_title=emp["role_title"],
        avatar_url=emp["avatar_url"],
        greeting_message=emp["greeting_message"],
        personality_style=emp["personality_style"],
        tone_balance=float(emp["tone_balance"]),
        response_depth=emp["response_depth"],
        empathy_level=float(emp["empathy_level"]),
        emoji_policy=emp["emoji_policy"],
        brand_voice_prompt=emp["brand_voice_prompt"],
        widget_color_hex=emp["widget_color_hex"],
        is_active=bool(emp["is_active"]),
        created_at=str(emp["created_at"]) if emp.get("created_at") else None
    )

@router.put("", response_model=AIEmployeeResponse)
def update_ai_employee(
    payload: AIEmployeeUpdate,
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(get_current_user)
):
    """
    Update AI Employee persona, tone, response depth, brand voice,
    and visual settings for the current tenant.
    """
    emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI employee not found.")

    emp_id = emp["id"]

    # Build dynamic update statement
    fields = []
    values = []

    update_data = payload.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        fields.append(f"{key} = ?")
        values.append(val)

    if not fields:
        return get_ai_employee(tenant_id)

    values.append(emp_id)
    values.append(tenant_id)

    query = f"UPDATE ai_employees SET {', '.join(fields)} WHERE id = ? AND tenant_id = ?;"
    db.execute(query, tuple(values))

    # Log audit event
    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'update', 'ai_employee_settings', ?);
        """,
        (f"aud_{uuid.uuid4().hex[:12]}", tenant_id, user["id"], str(list(update_data.keys())))
    )

    return get_ai_employee(tenant_id)
