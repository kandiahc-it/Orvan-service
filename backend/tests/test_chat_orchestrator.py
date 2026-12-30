import json
import uuid
from fastapi.testclient import TestClient
from database.connection import db
from orchestrator.engine import pipeline_engine

def test_stage_1_observe_sentiment_and_intent():
    """Verify Stage 1 Observe parses intent, frustration, and escalation triggers."""
    # 1. Neutral Greeting
    obs_greet = pipeline_engine.stage_1_observe("Hello there!")
    assert obs_greet["intent"] == "greeting"
    assert obs_greet["frustration_score"] <= 0.2
    assert obs_greet["should_escalate"] is False

    # 2. Highly Frustrated Complaint
    obs_angry = pipeline_engine.stage_1_observe("THIS SERVICE IS AN UNACCEPTABLE SCAM! I DEMAND A REFUND IMMEDIATELY!!")
    assert obs_angry["frustration_score"] >= 0.85
    assert obs_angry["should_escalate"] is True

    # 3. Explicit Human Request
    obs_human = pipeline_engine.stage_1_observe("Can I please talk to a real human agent?")
    assert obs_human["explicit_human_request"] is True
    assert obs_human["should_escalate"] is True


def test_stage_4_deterministic_tool_execution(client: TestClient):
    """Verify Stage 4 executes authorized tools and logs to actions table."""
    # Register tenant
    email = f"owner_act_{uuid.uuid4().hex[:6]}@example.com"
    resp = client.post("/api/v1/auth/register", json={
        "business_name": "Logistics Store",
        "email": email,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token = resp.json()["access_token"]
    tenant_id = resp.json()["tenant_id"]

    # Inquire about order status
    chat_resp = client.post(
        "/api/v1/chat/message",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "Can you check order #ORD-4491?"}
    )
    assert chat_resp.status_code == 200
    data = chat_resp.json()
    assert "ORD-4491" in data["reply_text"]
    assert "In Transit" in data["reply_text"]

    # Verify committed to actions table
    actions = db.fetch_all("SELECT tool_name, execution_status, response_payload FROM actions WHERE tenant_id = ?;", (tenant_id,))
    assert len(actions) >= 1
    assert actions[0]["tool_name"] == "check_order_status"
    assert actions[0]["execution_status"] == "success"


def test_stage_5_human_escalation_and_handoff_brief(client: TestClient):
    """
    Verify Stage 5 escalation handoff:
    - Sets session_status to 'pending_human'
    - Generates automated 3-sentence handoff brief
    - Allows human agent to step in with reply
    """
    email = f"owner_esc_{uuid.uuid4().hex[:6]}@example.com"
    resp = client.post("/api/v1/auth/register", json={
        "business_name": "Escalation Store",
        "email": email,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token = resp.json()["access_token"]
    tenant_id = resp.json()["tenant_id"]

    # Customer asks for human
    msg_resp = client.post(
        "/api/v1/chat/message",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "I need to speak to a human manager right now."}
    )
    assert msg_resp.status_code == 200
    res = msg_resp.json()
    assert res["escalated"] is True
    conv_id = res["conversation_id"]

    # Verify conversation status and 3-sentence brief in database
    conv = db.fetch_one("SELECT session_status, summary, escalation_reason FROM conversations WHERE id = ?;", (conv_id,))
    assert conv["session_status"] == "pending_human"
    assert "Core Inquiry:" in conv["summary"]
    assert "Attempted Path:" in conv["summary"]
    assert "Blocker / Reason:" in conv["summary"]

    # Human agent steps in to reply
    reply_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/reply",
        headers={"Authorization": f"Bearer {token}"},
        json={"message_text": "Hello, I am Sarah from customer support. I am taking over your inquiry."}
    )
    assert reply_resp.status_code == 200
    assert reply_resp.json()["session_status"] == "human_active"

    # Verify transcript contains both messages
    transcript_resp = client.get(
        f"/api/v1/chat/conversations/{conv_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert transcript_resp.status_code == 200
    msgs = transcript_resp.json()["messages"]
    assert len(msgs) >= 3
    senders = [m["sender_type"] for m in msgs]
    assert "customer" in senders
    assert "ai" in senders
    assert "human_agent" in senders


def test_chat_streaming_sse(client: TestClient):
    """Verify Task 3.2 real-time streaming endpoint via SSE."""
    email = f"owner_stream_{uuid.uuid4().hex[:6]}@example.com"
    resp = client.post("/api/v1/auth/register", json={
        "business_name": "Stream Store",
        "email": email,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token = resp.json()["access_token"]

    stream_resp = client.post(
        "/api/v1/chat/message",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "Hello!", "stream": True}
    )
    assert stream_resp.status_code == 200
    assert "text/event-stream" in stream_resp.headers["content-type"]
    body = stream_resp.text
    assert "data: " in body
    assert "[DONE]" in body
