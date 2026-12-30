import uuid
import pytest
from database.connection import db
from fastapi.testclient import TestClient
from core.security import create_access_token
from app.main import app

client = TestClient(app)

def test_knowledge_gap_harvest_and_faq_approval():
    tenant_id = f"ten_kg_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_id, "Knowledge Gap Tenant"))

    user_id = f"usr_kg_{uuid.uuid4().hex[:8]}"
    db.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role) VALUES (?, ?, ?, 'hash', 'admin');",
        (user_id, tenant_id, f"admin_{user_id[:6]}@example.com")
    )

    emp_id = f"emp_kg_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'FAQ Specialist');", (emp_id, tenant_id))

    conv_id = f"cnv_kg_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO conversations (id, tenant_id, ai_employee_id) VALUES (?, ?, ?);", (conv_id, tenant_id, emp_id))

    # Log an ungrounded customer question
    gap_id = f"gap_{uuid.uuid4().hex[:8]}"
    question = "Do you offer free international returns for enterprise customers?"
    db.execute(
        """
        INSERT INTO knowledge_feedback (id, tenant_id, conversation_id, unanswered_question, assigned_status)
        VALUES (?, ?, ?, ?, 'backlog');
        """,
        (gap_id, tenant_id, conv_id, question)
    )

    # 1. Fetch gaps via API using Bearer Token
    token = create_access_token({"sub": user_id, "tenant_id": tenant_id})
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get("/api/v1/knowledge/gaps", headers=headers)
    assert resp.status_code == 200
    gaps = resp.json()
    assert any(g["id"] == gap_id for g in gaps)

    # 2. Approve as FAQ and index into vector store
    approved_answer = "Yes, enterprise tier customers receive complimentary international return labels via DHL Express."
    approve_resp = client.post(
        f"/api/v1/knowledge/gaps/{gap_id}/approve",
        headers=headers,
        json={"human_approved_answer": approved_answer}
    )
    assert approve_resp.status_code == 200
    approve_data = approve_resp.json()
    assert approve_data["status"] == "success"
    assert approve_data["chunks_indexed"] >= 1

    # 3. Verify in database: status changed to published
    updated_gap = db.fetch_one("SELECT assigned_status, human_approved_answer FROM knowledge_feedback WHERE id = ?;", (gap_id,))
    assert updated_gap["assigned_status"] == "published"
    assert updated_gap["human_approved_answer"] == approved_answer

    # 4. Verify document was created and chunked
    doc = db.fetch_one("SELECT id, source_type, status FROM documents WHERE id = ?;", (approve_data["document_id"],))
    assert doc is not None
    assert doc["source_type"] == "manual_faq"
    assert doc["status"] == "indexed"
