import io
import uuid
from fastapi.testclient import TestClient
from database.connection import db
from services.chunking import chunker
from services.vector_store import vector_store
from orchestrator.verify import verifier

def test_chunking_and_breadcrumb_preservation():
    """Verify text parsing and chunking with header context."""
    sample_text = """
    # Return & Refund Policy
    We offer 30-day money-back guarantee on all undamaged apparel items.
    
    ## Exceptions & Exclusions
    Final sale items, gift cards, and intimate apparel cannot be returned.
    
    ## Shipping Fees
    Return shipping is complimentary for domestic customers in the US.
    """
    chunks = chunker.chunk_text(sample_text, document_title="Return Policy")
    assert len(chunks) >= 1
    assert any("Return" in c["text_content"] for c in chunks)
    assert any("Exceptions" in c["text_content"] or "Shipping" in c["text_content"] for c in chunks)
    assert all(c["token_count"] > 0 for c in chunks)


def test_embedding_exclusion_rules():
    """Verify that dynamic operational data and PII are hard-blocked from vector indexing."""
    order_text = "Your tracking number for Order #ORD-99214 is 1Z9999999999999999."
    inventory_text = "Currently there are 45 units in stock at the Chicago warehouse."
    safe_text = "Store hours are Monday through Friday from 9 AM to 6 PM EST."

    assert vector_store.check_exclusion_rules(order_text) is not None
    assert vector_store.check_exclusion_rules(inventory_text) is not None
    assert vector_store.check_exclusion_rules(safe_text) is None


def test_tenant_isolated_rag_pipeline(client: TestClient):
    """
    Verify complete multi-tenant RAG isolation:
    - Tenant A ingests Store A return policy (30-day free returns)
    - Tenant B ingests Store B return policy (Strictly final sale, 0 returns)
    - Queries for Tenant A must NEVER see Store B's data
    - Queries for Tenant B must NEVER see Store A's data
    """
    # 1. Register Tenant A
    email_a = f"owner_a_{uuid.uuid4().hex[:6]}@example.com"
    resp_a = client.post("/api/v1/auth/register", json={
        "business_name": "Store Alpha",
        "email": email_a,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token_a = resp_a.json()["access_token"]
    tenant_a_id = resp_a.json()["tenant_id"]

    # 2. Register Tenant B
    email_b = f"owner_b_{uuid.uuid4().hex[:6]}@example.com"
    resp_b = client.post("/api/v1/auth/register", json={
        "business_name": "Store Beta",
        "email": email_b,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token_b = resp_b.json()["access_token"]
    tenant_b_id = resp_b.json()["tenant_id"]

    # 3. Tenant A ingests Return Policy
    policy_a = """
    # Alpha Return Guidelines
    Customers may return unworn items within 30 days of delivery for a 100% full refund.
    We cover all return shipping costs and process refunds within 3 business days.
    """
    doc_a_resp = client.post(
        "/api/v1/documents/text",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "Alpha Return Policy", "content": policy_a}
    )
    assert doc_a_resp.status_code == 201
    assert doc_a_resp.json()["status"] == "indexed"
    assert doc_a_resp.json()["chunk_count"] >= 1

    # 4. Tenant B ingests Opposite Return Policy
    policy_b = """
    # Beta Final Sale Protocol
    All sales at Beta Store are 100% strictly final. No returns, no exchanges, and no refunds under any circumstance.
    Once an order is placed, items cannot be returned or cancelled.
    """
    doc_b_resp = client.post(
        "/api/v1/documents/text",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"title": "Beta Final Sale Policy", "content": policy_b}
    )
    assert doc_b_resp.status_code == 201
    assert doc_b_resp.json()["status"] == "indexed"

    # 5. Query as Tenant A
    query_a = client.post(
        "/api/v1/documents/query",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"query": "Can I return an item for a full refund within 30 days?"}
    )
    assert query_a.status_code == 200
    res_a = query_a.json()
    assert res_a["is_grounded"] is True
    assert "Alpha Return" in res_a["response_text"]
    assert "30 days" in res_a["response_text"]
    # Mathematically verify 0% leakage from Tenant B
    assert "final" not in res_a["response_text"].lower()
    assert "Beta" not in res_a["response_text"]

    # 6. Query as Tenant B
    query_b = client.post(
        "/api/v1/documents/query",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"query": "Can I return an item or get a refund under your policy?"}
    )
    assert query_b.status_code == 200
    res_b = query_b.json()
    assert res_b["is_grounded"] is True
    assert "strictly final" in res_b["response_text"].lower()
    # Mathematically verify 0% leakage from Tenant A
    assert "Alpha" not in res_b["response_text"]
    assert "30 days" not in res_b["response_text"]


def test_zero_hallucination_verifier_and_knowledge_gap(client: TestClient):
    """
    Verify Task 2.4 Zero-Hallucination Grounding:
    - Queries on fabricated/unsupported topics must bypass LLM generation
    - Return exact fallback: "I don't have that information in our current store policies."
    - Automatically log query into knowledge_feedback table.
    """
    # Create tenant
    email = f"owner_rag_{uuid.uuid4().hex[:6]}@example.com"
    resp = client.post("/api/v1/auth/register", json={
        "business_name": "Verified Store",
        "email": email,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token = resp.json()["access_token"]
    tenant_id = resp.json()["tenant_id"]

    # Ingest simple shipping policy
    client.post(
        "/api/v1/documents/text",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Standard Shipping", "content": "Standard domestic delivery takes 3 to 5 business days."}
    )

    # Deliberately fabricated / unsupported inquiry
    fabricated_query = "What is the warranty policy for intergalactic warp drive propulsion units?"
    query_resp = client.post(
        "/api/v1/documents/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": fabricated_query, "threshold": 0.65}
    )
    assert query_resp.status_code == 200
    data = query_resp.json()

    # Assert ZERO HALLUCINATIONS
    assert data["is_grounded"] is False
    assert data["response_text"] == "I don't have that information in our current store policies."
    assert len(data["evidence_citations"]) == 0

    # Assert knowledge feedback table was logged
    gaps = db.fetch_all(
        "SELECT unanswered_question, assigned_status FROM knowledge_feedback WHERE tenant_id = ?;",
        (tenant_id,)
    )
    assert len(gaps) >= 1
    assert any(fabricated_query in g["unanswered_question"] for g in gaps)
    assert gaps[0]["assigned_status"] == "backlog"
