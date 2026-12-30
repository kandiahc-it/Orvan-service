import hashlib
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from core.auth import get_current_tenant_id
from database.connection import db
from services.chunking import DocumentChunker, chunker
from services.vector_store import vector_store

router = APIRouter(prefix="/knowledge", tags=["Knowledge Gaps & FAQ Publishing"])

class ApproveGapRequest(BaseModel):
    human_approved_answer: str

@router.get("/gaps")
def list_knowledge_gaps(tenant_id: str = Depends(get_current_tenant_id)):
    """
    Returns unanswered queries logged by the Grounding Verifier for the current tenant.
    """
    rows = db.fetch_all(
        """
        SELECT kf.id, kf.tenant_id, kf.conversation_id, kf.unanswered_question,
               kf.assigned_status, kf.human_approved_answer, kf.created_at,
               c.customer_identifier
        FROM knowledge_feedback kf
        LEFT JOIN conversations c ON kf.conversation_id = c.id
        WHERE kf.tenant_id = ?
        ORDER BY kf.created_at DESC;
        """,
        (tenant_id,)
    )
    return rows

@router.post("/gaps/{gap_id}/approve")
def approve_and_index_gap(
    gap_id: str,
    payload: ApproveGapRequest,
    tenant_id: str = Depends(get_current_tenant_id)
):
    """
    Approves an unanswered customer query as a verified FAQ,
    updates status to 'published', chunks the Q&A pair,
    and indexes it immediately into the tenant-isolated LanceDB vector store.
    """
    answer_text = payload.human_approved_answer.strip()
    if not answer_text:
        raise HTTPException(status_code=400, detail="Approved answer cannot be empty.")

    # 1. Verify existence for tenant
    gap = db.fetch_one(
        "SELECT id, unanswered_question, conversation_id FROM knowledge_feedback WHERE id = ? AND tenant_id = ?;",
        (gap_id, tenant_id)
    )
    if not gap:
        raise HTTPException(status_code=404, detail="Knowledge gap record not found.")

    question = gap["unanswered_question"]

    # 2. Update knowledge_feedback status
    db.execute(
        """
        UPDATE knowledge_feedback
        SET assigned_status = 'published', human_approved_answer = ?
        WHERE id = ? AND tenant_id = ?;
        """,
        (answer_text, gap_id, tenant_id)
    )

    # 3. Create a Document record in documents table
    emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
    emp_id = emp["id"] if emp else "emp_default"

    doc_id = f"doc_faq_{uuid.uuid4().hex[:10]}"
    title = f"FAQ: {question[:50]}"
    combined_faq_text = f"Question: {question}\nAnswer: {answer_text}"
    content_hash = hashlib.sha256(combined_faq_text.encode("utf-8")).hexdigest()

    db.execute(
        """
        INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, title, content_hash, status)
        VALUES (?, ?, ?, 'manual_faq', ?, ?, 'indexed');
        """,
        (doc_id, tenant_id, emp_id, title, content_hash)
    )

    # 4. Chunk & Embed into Vector Memory
    raw_chunks = chunker.chunk_text(
        text=combined_faq_text,
        document_title=title
    )

    chunks_payload = []
    for c in raw_chunks:
        chunk_db_id = f"chk_{uuid.uuid4().hex[:12]}"
        vector_id = str(uuid.uuid4())

        db.execute(
            """
            INSERT INTO document_chunks (id, tenant_id, document_id, vector_id, chunk_index, token_count, text_content)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (chunk_db_id, tenant_id, doc_id, vector_id, c["chunk_index"], c["token_count"], c["text_content"])
        )

        chunks_payload.append({
            "chunk_id": chunk_db_id,
            "vector_id": vector_id,
            "text_content": c["text_content"]
        })

    indexed = vector_store.index_chunks(
        tenant_id=tenant_id,
        ai_employee_id=emp_id,
        document_id=doc_id,
        chunks=chunks_payload
    )

    return {
        "status": "success",
        "message": f"Knowledge gap approved and indexed into vector memory ({len(indexed)} chunks).",
        "gap_id": gap_id,
        "document_id": doc_id,
        "chunks_indexed": len(indexed)
    }

@router.get("/stats")
def get_knowledge_stats(tenant_id: str = Depends(get_current_tenant_id)):
    """Returns gap harvest metrics for the dashboard."""
    total_gaps = db.fetch_one("SELECT COUNT(*) as count FROM knowledge_feedback WHERE tenant_id = ?;", (tenant_id,))
    backlog_gaps = db.fetch_one("SELECT COUNT(*) as count FROM knowledge_feedback WHERE tenant_id = ? AND assigned_status = 'backlog';", (tenant_id,))
    published_gaps = db.fetch_one("SELECT COUNT(*) as count FROM knowledge_feedback WHERE tenant_id = ? AND assigned_status = 'published';", (tenant_id,))

    return {
        "total": total_gaps["count"] if total_gaps else 0,
        "backlog": backlog_gaps["count"] if backlog_gaps else 0,
        "published": published_gaps["count"] if published_gaps else 0
    }
