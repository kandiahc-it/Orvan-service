import json
import uuid
import pytest
from database.connection import db
from services.permissions import permissions_engine
from tools.executor import tool_executor
from orchestrator.engine import pipeline_engine

def test_tool_permission_defaults_and_explicit_disable():
    tenant_id = f"ten_perm_{uuid.uuid4().hex[:8]}"
    db.execute(
        "INSERT INTO tenants (id, business_name) VALUES (?, ?);",
        (tenant_id, "Permissions Test Tenant")
    )

    # 1. Default safe read tool is permitted
    check_read = permissions_engine.check_tool_permission(tenant_id, "check_order_status")
    assert check_read["allowed"] is True
    assert check_read["status"] == "authorized"

    # 2. Unknown ungranted tool is rejected
    check_unknown = permissions_engine.check_tool_permission(tenant_id, "delete_customer_database")
    assert check_unknown["allowed"] is False
    assert check_unknown["status"] == "unauthorized"

    # 3. Explicitly disable check_order_status in permissions table
    perm_id = f"prm_{uuid.uuid4().hex[:8]}"
    db.execute(
        """
        INSERT INTO permissions (id, tenant_id, tool_name, access_type, is_enabled, rate_limit_per_session)
        VALUES (?, ?, 'check_order_status', 'read', 0, 5);
        """,
        (perm_id, tenant_id)
    )

    check_disabled = permissions_engine.check_tool_permission(tenant_id, "check_order_status")
    assert check_disabled["allowed"] is False
    assert check_disabled["status"] == "disabled"

def test_tool_session_rate_limiting():
    tenant_id = f"ten_rate_{uuid.uuid4().hex[:8]}"
    conv_id = f"cnv_rate_{uuid.uuid4().hex[:8]}"
    emp_id = f"emp_rate_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_id, "Rate Limit Tenant"))
    db.execute("INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'Rate Limit Worker');", (emp_id, tenant_id))
    db.execute("INSERT INTO conversations (id, tenant_id, ai_employee_id) VALUES (?, ?, ?);", (conv_id, tenant_id, emp_id))

    # Configure tool with rate limit of 2 calls per session
    perm_id = f"prm_{uuid.uuid4().hex[:8]}"
    db.execute(
        """
        INSERT INTO permissions (id, tenant_id, tool_name, access_type, is_enabled, rate_limit_per_session)
        VALUES (?, ?, 'check_order_status', 'read', 1, 2);
        """,
        (perm_id, tenant_id)
    )

    # Call 1: success
    res1 = tool_executor.execute_tool(tenant_id, "check_order_status", {"order_id": "ORD-101"}, conv_id)
    assert res1["success"] is True

    # Call 2: success
    res2 = tool_executor.execute_tool(tenant_id, "check_order_status", {"order_id": "ORD-102"}, conv_id)
    assert res2["success"] is True

    # Call 3: should be rate limited!
    res3 = tool_executor.execute_tool(tenant_id, "check_order_status", {"order_id": "ORD-103"}, conv_id)
    assert res3["success"] is False
    assert res3["status"] == "rejected"
    assert "rate limit exceeded" in res3["error"].lower()

def test_business_rules_escalation_override():
    tenant_id = f"ten_brule_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_id, "Business Rules Tenant"))

    # Add business rule: escalation trigger on legal words
    rule_id = f"rul_{uuid.uuid4().hex[:8]}"
    db.execute(
        """
        INSERT INTO business_rules (id, tenant_id, rule_type, condition_pattern, enforcement_action, is_active)
        VALUES (?, ?, 'escalation_trigger', 'lawsuit|lawyer|attorney|sue', 'handoff_human', 1);
        """,
        (rule_id, tenant_id)
    )

    # Stage 1 Observe with benign message
    obs_benign = pipeline_engine.stage_1_observe("Can I check my return window?", tenant_id=tenant_id)
    assert obs_benign["should_escalate"] is False

    # Stage 1 Observe with triggering message
    obs_triggered = pipeline_engine.stage_1_observe("I am calling my attorney to sue your company!", tenant_id=tenant_id)
    assert obs_triggered["should_escalate"] is True
    assert "Business Rule Triggered" in obs_triggered["escalation_reason"]

def test_deterministic_order_lookup_success_and_audit():
    tenant_id = f"ten_exec_{uuid.uuid4().hex[:8]}"
    conv_id = f"cnv_exec_{uuid.uuid4().hex[:8]}"
    emp_id = f"emp_exec_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_id, "Executor Tenant"))
    db.execute("INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'Executor Worker');", (emp_id, tenant_id))
    db.execute("INSERT INTO conversations (id, tenant_id, ai_employee_id) VALUES (?, ?, ?);", (conv_id, tenant_id, emp_id))

    # Successful call
    res = tool_executor.execute_tool(
        tenant_id=tenant_id,
        tool_name="check_order_status",
        parameters={"order_id": "ORD-8850"},
        conversation_id=conv_id
    )

    assert res["success"] is True
    assert res["data"]["order_id"] == "ORD-8850"
    assert res["data"]["status"] == "In Transit"
    assert res["data"]["tracking_code"] == "TRK-ORD-8850"

    # Verify action logged
    action = db.fetch_one(
        "SELECT tool_name, execution_status, verification_passed FROM actions WHERE tenant_id = ? AND conversation_id = ?;",
        (tenant_id, conv_id)
    )
    assert action is not None
    assert action["tool_name"] == "check_order_status"
    assert action["execution_status"] == "success"
    assert action["verification_passed"] == 1

    # Verify audit log recorded
    audit = db.fetch_one(
        "SELECT action_type, resource_type FROM audit_logs WHERE tenant_id = ?;",
        (tenant_id,)
    )
    assert audit is not None
    assert "tool_success:check_order_status" in audit["action_type"]

def test_order_not_found_fails_without_guessing():
    tenant_id = f"ten_notfound_{uuid.uuid4().hex[:8]}"
    conv_id = f"cnv_notfound_{uuid.uuid4().hex[:8]}"
    emp_id = f"emp_nf_{uuid.uuid4().hex[:8]}"
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, ?);", (tenant_id, "Not Found Tenant"))
    db.execute("INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'Not Found Worker');", (emp_id, tenant_id))
    db.execute("INSERT INTO conversations (id, tenant_id, ai_employee_id) VALUES (?, ?, ?);", (conv_id, tenant_id, emp_id))

    # Query with UNKNOWN
    res = tool_executor.execute_tool(
        tenant_id=tenant_id,
        tool_name="check_order_status",
        parameters={"order_id": "ORD-UNKNOWN-999"},
        conversation_id=conv_id
    )

    assert res["success"] is False
    assert res["status"] == "failed"
    assert "not found" in res["error"].lower()

    # Verify action logged as failed
    action = db.fetch_one(
        "SELECT execution_status, verification_passed FROM actions WHERE tenant_id = ? AND conversation_id = ?;",
        (tenant_id, conv_id)
    )
    assert action["execution_status"] == "failed"
    assert action["verification_passed"] == 0
