import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from core.auth import get_current_tenant_id
from database.connection import db
from orchestrator.engine import ORVANPipelineEngine, pipeline_engine

router = APIRouter(prefix="/chat", tags=["Live Chat & Orchestrator"])

# ------------------------------------------------------------------------------
# Schemas
# ------------------------------------------------------------------------------
class ChatMessageRequest(BaseModel):
    conversation_id: Optional[str] = None
    customer_identifier: Optional[str] = None
    message: str
    stream: bool = False

class HumanReplyRequest(BaseModel):
    message_text: str

class MessageResponse(BaseModel):
    conversation_id: str
    message_id: str
    reply_text: str
    is_grounded: bool
    confidence_score: float
    evidence_citations: List[str]
    escalated: bool
    escalation_brief: Optional[str] = None
    stage_latencies_ms: Dict[str, float]

# ------------------------------------------------------------------------------
# Dependency to resolve tenant_id for both authenticated admins and public widgets
# ------------------------------------------------------------------------------
def resolve_tenant_id(
    request: Request,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID")
) -> str:
    """
    Resolves tenant_id either from request state (auth token),
    X-Tenant-ID header (used by public chat widget), or tenant_id query param.
    """
    tenant_id = getattr(request.state, "tenant_id", None) or x_tenant_id or request.query_params.get("tenant_id")
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required tenant identification (X-Tenant-ID, query param, or Bearer Token)."
        )
    return tenant_id

# ------------------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------------------
@router.get("/config")
def get_chat_widget_config(
    tenant_id: str = Depends(resolve_tenant_id)
):
    """
    Public configuration endpoint for embeddable widget and live simulator:
    Returns the AI employee's custom visual styling, name, role title, and greeting.
    """
    emp = db.fetch_one(
        """
        SELECT name, role_title, avatar_url, greeting_message,
               widget_color_hex, is_active
        FROM ai_employees
        WHERE tenant_id = ?
        LIMIT 1;
        """,
        (tenant_id,)
    )
    if not emp:
        return {
            "name": "Support Specialist",
            "role_title": "Support Specialist",
            "greeting_message": "Hello! How can I assist you today?",
            "widget_color_hex": "#4F46E5",
            "is_active": True
        }

    return {
        "name": emp["name"] or "Support Specialist",
        "role_title": emp["role_title"] or "Support Specialist",
        "avatar_url": emp["avatar_url"],
        "greeting_message": emp["greeting_message"] or "Hello! How can I assist you today?",
        "widget_color_hex": emp["widget_color_hex"] or "#4F46E5",
        "is_active": bool(emp["is_active"])
    }
@router.post("/message", response_model=MessageResponse)
async def send_chat_message(
    payload: ChatMessageRequest,
    tenant_id: str = Depends(resolve_tenant_id)
):
    """
    Primary chat interface executing the 5-Stage ORVAN processing pipeline:
    Observe -> Reason -> Verify -> Act -> Navigate.
    Logs transcript history, evaluates sentiment, enforces zero-hallucinations,
    and returns citations and confidence scores.
    """
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    if not payload.stream:
        # Synchronous execution
        result = pipeline_engine.process_message(
            tenant_id=tenant_id,
            customer_message=payload.message,
            conversation_id=payload.conversation_id,
            customer_identifier=payload.customer_identifier
        )
        return MessageResponse(**result)

    # Streaming mode via Server-Sent Events (SSE)
    async def sse_event_stream():
        # Execute pipeline
        result = pipeline_engine.process_message(
            tenant_id=tenant_id,
            customer_message=payload.message,
            conversation_id=payload.conversation_id,
            customer_identifier=payload.customer_identifier
        )

        full_text = result["reply_text"]
        words = full_text.split(" ")

        # Stream words/tokens
        for i, word in enumerate(words):
            chunk_data = {"token": word + (" " if i < len(words) - 1 else "")}
            yield f"data: {json.dumps(chunk_data)}\n\n"

        # Final metadata event
        meta_data = {
            "conversation_id": result["conversation_id"],
            "message_id": result["message_id"],
            "is_grounded": result["is_grounded"],
            "confidence_score": result["confidence_score"],
            "evidence_citations": result["evidence_citations"],
            "escalated": result["escalated"],
            "stage_latencies_ms": result["stage_latencies_ms"]
        }
        yield f"event: metadata\ndata: {json.dumps(meta_data)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(sse_event_stream(), media_type="text/event-stream")

@router.get("/conversations")
def list_conversations(tenant_id: str = Depends(resolve_tenant_id)):
    """List customer support conversation threads for current tenant."""
    rows = db.fetch_all(
        """
        SELECT c.id, c.tenant_id, c.ai_employee_id, c.customer_identifier,
               c.session_status, c.resolution_type, c.summary, c.escalation_reason,
               c.created_at, c.updated_at,
               (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count,
               (SELECT message_text FROM messages m WHERE m.conversation_id = c.id ORDER BY sent_at DESC LIMIT 1) AS last_message
        FROM conversations c
        WHERE c.tenant_id = ?
        ORDER BY c.updated_at DESC
        LIMIT 50;
        """,
        (tenant_id,)
    )
    return rows

@router.get("/conversations/{conversation_id}")
def get_conversation_transcript(
    conversation_id: str,
    tenant_id: str = Depends(resolve_tenant_id)
):
    """Retrieve full transcript for an active or escalated chat session."""
    conv = db.fetch_one(
        "SELECT id, tenant_id, ai_employee_id, customer_identifier, session_status, summary, escalation_reason, created_at FROM conversations WHERE id = ? AND tenant_id = ?;",
        (conversation_id, tenant_id)
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    messages = db.fetch_all(
        """
        SELECT id, sender_type, message_text, evidence_citations, confidence_score, sent_at
        FROM messages
        WHERE conversation_id = ? AND tenant_id = ?
        ORDER BY sent_at ASC;
        """,
        (conversation_id, tenant_id)
    )

    return {
        "conversation": conv,
        "messages": messages
    }

@router.post("/conversations/{conversation_id}/reply")
def human_agent_reply(
    conversation_id: str,
    payload: HumanReplyRequest,
    tenant_id: str = Depends(resolve_tenant_id)
):
    """
    Enables a human support agent to reply to an escalated conversation,
    updating session_status to 'human_active'.
    """
    conv = db.fetch_one(
        "SELECT id, session_status FROM conversations WHERE id = ? AND tenant_id = ?;",
        (conversation_id, tenant_id)
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    msg_id = f"msg_hum_{conversation_id[:8]}"
    db.execute(
        """
        INSERT INTO messages (id, conversation_id, tenant_id, sender_type, message_text)
        VALUES (?, ?, ?, 'human_agent', ?);
        """,
        (msg_id, conversation_id, tenant_id, payload.message_text)
    )

    db.execute(
        """
        UPDATE conversations
        SET session_status = 'human_active', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?;
        """,
        (conversation_id,)
    )

    return {"status": "success", "message_id": msg_id, "session_status": "human_active"}

@router.post("/conversations/{conversation_id}/resolve")
def resolve_conversation(
    conversation_id: str,
    tenant_id: str = Depends(resolve_tenant_id)
):
    """
    Marks a customer conversation as resolved by human agent or supervisor.
    """
    conv = db.fetch_one(
        "SELECT id FROM conversations WHERE id = ? AND tenant_id = ?;",
        (conversation_id, tenant_id)
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    db.execute(
        """
        UPDATE conversations
        SET session_status = 'resolved', resolution_type = 'human_resolved', updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND tenant_id = ?;
        """,
        (conversation_id, tenant_id)
    )

    return {"status": "success", "conversation_id": conversation_id, "session_status": "resolved"}
