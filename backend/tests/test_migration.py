import uuid
import pytest
from database.connection import db

def test_all_13_tables_exist():
    """Verify all 13 relational DDL tables are created."""
    expected_tables = {
        "tenants",
        "users",
        "ai_employees",
        "documents",
        "document_chunks",
        "integrations",
        "permissions",
        "business_rules",
        "conversations",
        "messages",
        "actions",
        "knowledge_feedback",
        "audit_logs"
    }

    rows = db.fetch_all("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    existing_tables = {r["name"] for r in rows}

    assert expected_tables.issubset(existing_tables), f"Missing tables: {expected_tables - existing_tables}"


def test_foreign_key_on_delete_cascade():
    """
    Verify strict foreign key constraints and ON DELETE CASCADE:
    Deleting a tenant must cascade delete users, ai_employees, documents,
    chunks, conversations, messages, actions, etc.
    """
    tenant_id = f"ten_test_{uuid.uuid4().hex[:8]}"
    user_id = f"usr_test_{uuid.uuid4().hex[:8]}"
    ai_emp_id = f"emp_test_{uuid.uuid4().hex[:8]}"
    doc_id = f"doc_test_{uuid.uuid4().hex[:8]}"
    chunk_id = f"chk_test_{uuid.uuid4().hex[:8]}"
    conv_id = f"cnv_test_{uuid.uuid4().hex[:8]}"
    msg_id = f"msg_test_{uuid.uuid4().hex[:8]}"

    # 1. Insert Tenant
    db.execute(
        "INSERT INTO tenants (id, business_name, plan_tier) VALUES (?, 'Test Store', 'growth');",
        (tenant_id,)
    )

    # 2. Insert User
    db.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role) VALUES (?, ?, 't@test.com', 'hash', 'admin');",
        (user_id, tenant_id)
    )

    # 3. Insert AI Employee
    db.execute(
        "INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'Nova Support');",
        (ai_emp_id, tenant_id)
    )

    # 4. Insert Document & Chunk
    db.execute(
        "INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, title, content_hash) VALUES (?, ?, ?, 'pdf', 'Return Policy', 'abc123hash');",
        (doc_id, tenant_id, ai_emp_id)
    )
    db.execute(
        "INSERT INTO document_chunks (id, tenant_id, document_id, vector_id, chunk_index, token_count, text_content) VALUES (?, ?, ?, 'vec-uuid-1', 0, 120, 'Returns accepted within 30 days.');",
        (chunk_id, tenant_id, doc_id)
    )

    # 5. Insert Conversation & Message
    db.execute(
        "INSERT INTO conversations (id, tenant_id, ai_employee_id, customer_identifier) VALUES (?, ?, ?, 'cust_99');",
        (conv_id, tenant_id, ai_emp_id)
    )
    db.execute(
        "INSERT INTO messages (id, conversation_id, tenant_id, sender_type, message_text) VALUES (?, ?, ?, 'customer', 'Can I return this?');",
        (msg_id, conv_id, tenant_id)
    )

    # Confirm all inserted
    assert db.fetch_one("SELECT id FROM users WHERE id = ?;", (user_id,)) is not None
    assert db.fetch_one("SELECT id FROM ai_employees WHERE id = ?;", (ai_emp_id,)) is not None
    assert db.fetch_one("SELECT id FROM document_chunks WHERE id = ?;", (chunk_id,)) is not None
    assert db.fetch_one("SELECT id FROM messages WHERE id = ?;", (msg_id,)) is not None

    # 6. Delete Tenant
    db.execute("DELETE FROM tenants WHERE id = ?;", (tenant_id,))

    # 7. Assert ON DELETE CASCADE deleted all related records
    assert db.fetch_one("SELECT id FROM users WHERE id = ?;", (user_id,)) is None
    assert db.fetch_one("SELECT id FROM ai_employees WHERE id = ?;", (ai_emp_id,)) is None
    assert db.fetch_one("SELECT id FROM documents WHERE id = ?;", (doc_id,)) is None
    assert db.fetch_one("SELECT id FROM document_chunks WHERE id = ?;", (chunk_id,)) is None
    assert db.fetch_one("SELECT id FROM conversations WHERE id = ?;", (conv_id,)) is None
    assert db.fetch_one("SELECT id FROM messages WHERE id = ?;", (msg_id,)) is None
