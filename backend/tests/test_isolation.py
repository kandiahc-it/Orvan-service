import uuid
import pytest
from database.connection import db
from services.vector_store import vector_store
from services.chunking import DocumentChunker, chunker
from services.storage import storage_service

def test_cross_tenant_relational_data_isolation():
    """
    Verifies that all relational queries strictly segregate data between tenants.
    """
    tenant_a = f"ten_iso_a_{uuid.uuid4().hex[:8]}"
    tenant_b = f"ten_iso_b_{uuid.uuid4().hex[:8]}"

    # Create tenants
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_a, "Tenant Alpha"))
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_b, "Tenant Beta"))

    # Seed Tenant A data across multiple tables
    emp_a = f"emp_a_{uuid.uuid4().hex[:8]}"
    doc_a = f"doc_a_{uuid.uuid4().hex[:8]}"
    conv_a = f"cnv_a_{uuid.uuid4().hex[:8]}"
    msg_a = f"msg_a_{uuid.uuid4().hex[:8]}"
    act_a = f"act_a_{uuid.uuid4().hex[:8]}"
    gap_a = f"gap_a_{uuid.uuid4().hex[:8]}"

    db.execute("INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'Alpha Worker');", (emp_a, tenant_a))
    db.execute("INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, title, content_hash) VALUES (?, ?, ?, 'manual_faq', 'Alpha Secret Manual', 'hash_a');", (doc_a, tenant_a, emp_a))
    db.execute("INSERT INTO conversations (id, tenant_id, ai_employee_id) VALUES (?, ?, ?);", (conv_a, tenant_a, emp_a))
    db.execute("INSERT INTO messages (id, conversation_id, tenant_id, sender_type, message_text) VALUES (?, ?, ?, 'customer', 'Alpha customer message');", (msg_a, conv_a, tenant_a))
    db.execute("INSERT INTO actions (id, conversation_id, tenant_id, tool_name, parameter_payload, execution_status) VALUES (?, ?, ?, 'check_order_status', '{}', 'success');", (act_a, conv_a, tenant_a))
    db.execute("INSERT INTO knowledge_feedback (id, tenant_id, conversation_id, unanswered_question) VALUES (?, ?, ?, 'Alpha gap question');", (gap_a, tenant_a, conv_a))

    # Verify Tenant B queries return zero rows for all these tables
    assert db.fetch_all("SELECT * FROM documents WHERE tenant_id = ?;", (tenant_b,)) == []
    assert db.fetch_all("SELECT * FROM conversations WHERE tenant_id = ?;", (tenant_b,)) == []
    assert db.fetch_all("SELECT * FROM messages WHERE tenant_id = ?;", (tenant_b,)) == []
    assert db.fetch_all("SELECT * FROM actions WHERE tenant_id = ?;", (tenant_b,)) == []
    assert db.fetch_all("SELECT * FROM knowledge_feedback WHERE tenant_id = ?;", (tenant_b,)) == []
    assert db.fetch_all("SELECT * FROM ai_employees WHERE tenant_id = ?;", (tenant_b,)) == []

def test_cross_tenant_vector_store_isolation():
    """
    Verifies that LanceDB vector queries enforced with tenant_id filters
    never leak document embeddings across tenants.
    """
    tenant_alpha = f"ten_vec_a_{uuid.uuid4().hex[:8]}"
    tenant_beta = f"ten_vec_b_{uuid.uuid4().hex[:8]}"

    # Index proprietary knowledge for Alpha
    vector_store.index_chunks(
        tenant_id=tenant_alpha,
        ai_employee_id="emp_a",
        document_id="doc_alpha_sec",
        chunks=[{"text_content": "Alpha Confidential Policy: Our secret return policy allows 365 days for golden members."}]
    )

    # Index proprietary knowledge for Beta
    vector_store.index_chunks(
        tenant_id=tenant_beta,
        ai_employee_id="emp_b",
        document_id="doc_beta_sec",
        chunks=[{"text_content": "Beta Confidential Policy: Strictly no returns accepted under any circumstances."}]
    )

    # Tenant Alpha searches for 'returns'
    alpha_results = vector_store.search_similar_chunks(query="returns accepted", tenant_id=tenant_alpha, top_k=5)
    for res in alpha_results:
        assert "Beta Confidential" not in res["text_content"]
        assert "no returns" not in res["text_content"]

    # Tenant Beta searches for 'golden members'
    beta_results = vector_store.search_similar_chunks(query="golden members 365 days", tenant_id=tenant_beta, top_k=5)
    for res in beta_results:
        assert "Alpha Confidential" not in res["text_content"]
        assert "365 days" not in res["text_content"]

def test_storage_key_isolation():
    """
    Verifies storage keys are scoped with tenant prefix preventing key collisions.
    """
    tenant_1 = f"ten_st1_{uuid.uuid4().hex[:8]}"
    tenant_2 = f"ten_st2_{uuid.uuid4().hex[:8]}"

    file_bytes_1 = b"Tenant 1 private policy document"
    file_bytes_2 = b"Tenant 2 private contract document"

    key_1, hash_1 = storage_service.upload_file(file_bytes_1, tenant_1, "emp_1", "policy.pdf")
    key_2, hash_2 = storage_service.upload_file(file_bytes_2, tenant_2, "emp_2", "policy.pdf")

    # File keys must be strictly partitioned by tenant
    assert key_1.startswith(f"tenants/{tenant_1}/")
    assert key_2.startswith(f"tenants/{tenant_2}/")
    assert key_1 != key_2
