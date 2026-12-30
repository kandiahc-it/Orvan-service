import re
from typing import Any, Dict, List, Optional, Tuple
from database.connection import db

class PermissionsEngine:
    """
    Tenant-Isolated Permissions & Business Rules Engine:
    - Enforces tool permissions per tenant from the `permissions` table.
    - Limits action frequencies per session via `rate_limit_per_session`.
    - Evaluates declarative `business_rules` for condition patterns,
      forbidden claims, scope limits, and human escalation triggers.
    """

    def check_tool_permission(
        self,
        tenant_id: str,
        tool_name: str,
        conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validates if a tenant has enabled this tool and satisfies rate limits.
        """
        perm = db.fetch_one(
            """
            SELECT is_enabled, access_type, requires_human_approval, rate_limit_per_session
            FROM permissions
            WHERE tenant_id = ? AND tool_name = ?;
            """,
            (tenant_id, tool_name)
        )

        # Default policy:
        # If no explicit permission entry exists, standard read-only tool 'check_order_status'
        # is allowed by default with limit 5; transactional/write tools are disabled.
        if not perm:
            if tool_name in ["check_order_status", "query_inventory"]:
                is_enabled = 1
                access_type = "read"
                requires_human = 0
                rate_limit = 5
            else:
                return {
                    "allowed": False,
                    "reason": f"Tool '{tool_name}' has not been configured or granted for tenant.",
                    "status": "unauthorized"
                }
        else:
            is_enabled = perm.get("is_enabled", 1)
            access_type = perm.get("access_type", "read")
            requires_human = perm.get("requires_human_approval", 0)
            rate_limit = perm.get("rate_limit_per_session", 5)

        if not is_enabled:
            return {
                "allowed": False,
                "reason": f"Tool '{tool_name}' is disabled by organizational security policy.",
                "status": "disabled"
            }

        if requires_human:
            return {
                "allowed": False,
                "reason": f"Tool '{tool_name}' requires human agent supervisor approval.",
                "status": "requires_human_approval"
            }

        # Check rate limit per session in actions table
        if conversation_id:
            count_row = db.fetch_one(
                """
                SELECT COUNT(*) as action_count
                FROM actions
                WHERE tenant_id = ? AND conversation_id = ? AND tool_name = ?;
                """,
                (tenant_id, conversation_id, tool_name)
            )
            action_count = count_row.get("action_count", 0) if count_row else 0
            if action_count >= rate_limit:
                return {
                    "allowed": False,
                    "reason": f"Session rate limit exceeded for '{tool_name}' (Limit: {rate_limit} calls per session).",
                    "status": "rate_limited"
                }

        return {
            "allowed": True,
            "access_type": access_type,
            "rate_limit": rate_limit,
            "status": "authorized"
        }

    def evaluate_business_rules(
        self,
        tenant_id: str,
        message: str
    ) -> List[Dict[str, Any]]:
        """
        Evaluates active business rules for the tenant against incoming messages.
        Returns a list of triggered rule enforcements.
        """
        rules = db.fetch_all(
            """
            SELECT id, rule_type, condition_pattern, enforcement_action
            FROM business_rules
            WHERE tenant_id = ? AND is_active = 1;
            """,
            (tenant_id,)
        )

        triggered = []
        for r in rules:
            pattern = r.get("condition_pattern", "")
            action = r.get("enforcement_action", "")
            rule_type = r.get("rule_type", "")

            try:
                if re.search(pattern, message, re.IGNORECASE):
                    triggered.append({
                        "rule_id": r.get("id"),
                        "rule_type": rule_type,
                        "enforcement_action": action,
                        "condition_pattern": pattern
                    })
            except re.error:
                # Substring fallback if invalid regex
                if pattern.lower() in message.lower():
                    triggered.append({
                        "rule_id": r.get("id"),
                        "rule_type": rule_type,
                        "enforcement_action": action,
                        "condition_pattern": pattern
                    })

        return triggered

permissions_engine = PermissionsEngine()
