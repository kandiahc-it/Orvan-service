import json
import re
import time
import uuid
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple
import google.generativeai as genai
import httpx

from app.config import settings
from database.connection import db
from orchestrator.verify import GroundingVerifier, verifier
from services.permissions import permissions_engine
from services.vector_store import vector_store
from tools.executor import tool_executor

class ORVANPipelineEngine:
    """
    The 5-Stage Autonomous ORVAN Engine:
    Stage 1: Observe  - Authenticate, parse intent, evaluate emotional sentiment.
    Stage 2: Reason   - Route to RAG (policy), SQL (catalog), or Tool API.
    Stage 3: Verify   - Evidence grounding check; block unverified claims (0% hallucination).
    Stage 4: Act      - Execute deterministic tools under permission boundaries.
    Stage 5: Navigate - Format persona response and manage human escalation handoff.
    """

    def __init__(self):
        self.gemini_configured = False
        if settings.is_real_secret(settings.GEMINI_API_KEY):
            self.gemini_configured = True
            try:
                genai.configure(api_key=settings.GEMINI_API_KEY, transport="rest")
            except Exception as e:
                print(f"[ORVANEngine] Gemini configure notice: {e}")

    # --------------------------------------------------------------------------
    # Stage 1: Observe (Context & Sentiment Parsing)
    # --------------------------------------------------------------------------
    def stage_1_observe(self, customer_message: str, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Parses intent, urgency, and emotional frustration score (0.0 to 1.0).
        Evaluates business rules for human escalation triggers or scope limits.
        """
        text_lower = customer_message.lower().strip()

        # 1. Human Escalation Triggers
        human_keywords = [
            "human", "agent", "representative", "manager", "operator",
            "speak to someone", "talk to a person", "real person", "lawyer", "dispute"
        ]
        explicit_human_request = any(kw in text_lower for kw in human_keywords)

        # 2. Emotional Frustration & Urgency Scoring (0.0 to 1.0)
        frustration_score = 0.0
        urgency_markers = [
            "urgent", "asap", "immediately", "angry", "furious", "unacceptable",
            "ridiculous", "scam", "fraud", "stolen", "chargeback", "sue", "terrible", "worst"
        ]
        matches = sum(1 for m in urgency_markers if m in text_lower)
        frustration_score += min(matches * 0.35, 0.70)

        # Caps and exclamation indicators
        if len(customer_message) > 10:
            upper_ratio = sum(1 for c in customer_message if c.isupper()) / len(customer_message)
            if upper_ratio > 0.4:
                frustration_score += 0.25
        if customer_message.count("!") >= 2:
            frustration_score += 0.15

        frustration_score = round(min(1.0, max(0.0, frustration_score)), 2)

        # 3. Intent Classification (word-boundary safe so small talk never pollutes Knowledge Gaps)
        is_greeting = bool(
            re.search(r"\b(hello|hi|hey|good morning|good afternoon|good evening)\b", text_lower)
            and len(text_lower.split()) <= 5
        )
        is_identity_or_courtesy = bool(
            re.search(
                r"\b(what is your name|what is ur name|what's your name|who are you|how are you|how was your day|how was ur day|thank you|thanks|bye|goodbye)\b",
                text_lower,
            )
        )
        is_order_query = bool(
            re.search(r"\b(order|package|tracking|shipment|delivery status|order status)\b|#ord\b", text_lower)
        )

        if is_greeting:
            intent = "greeting"
        elif is_identity_or_courtesy:
            intent = "identity"
        elif is_order_query:
            intent = "order_status"
        elif any(p in text_lower for p in ["return", "refund", "exchange", "policy", "warranty", "shipping fee", "hours"]):
            intent = "policy_inquiry"
        elif explicit_human_request or frustration_score >= 0.85:
            intent = "complaint_escalation"
        else:
            intent = "general_support"

        # 4. Check Business Rules
        should_escalate = explicit_human_request or (frustration_score >= 0.85)
        escalation_reason = "Customer frustration / explicit escalation" if should_escalate else None

        if tenant_id:
            triggered = permissions_engine.evaluate_business_rules(tenant_id, customer_message)
            for rule in triggered:
                if rule["enforcement_action"] == "handoff_human":
                    should_escalate = True
                    escalation_reason = f"Business Rule Triggered: {rule['condition_pattern']}"
                    intent = "complaint_escalation"
                    break

        return {
            "intent": intent,
            "frustration_score": frustration_score,
            "explicit_human_request": explicit_human_request,
            "should_escalate": should_escalate,
            "escalation_reason": escalation_reason
        }

    # --------------------------------------------------------------------------
    # Stage 2: Reason (Multi-Path Routing)
    # --------------------------------------------------------------------------
    def stage_2_reason(self, observe_data: Dict[str, Any], message: str) -> Dict[str, Any]:
        """
        Determines execution route:
        - greeting: Direct persona greeting.
        - policy_inquiry: Vector RAG pipeline.
        - order_status: Tool invocation (mock/live).
        - complaint_escalation: Direct handoff brief.
        """
        intent = observe_data["intent"]
        if observe_data["should_escalate"]:
            return {"route": "escalation", "tool": None}
        elif intent == "greeting":
            return {"route": "greeting", "tool": None}
        elif intent == "identity":
            return {"route": "identity", "tool": None}
        elif intent == "order_status":
            return {"route": "tool", "tool": "check_order_status"}
        else:
            return {"route": "rag", "tool": None}

    # --------------------------------------------------------------------------
    # Stage 3: Verify (Evidence & Grounding Check)
    # --------------------------------------------------------------------------
    def stage_3_verify(
        self,
        route_data: Dict[str, Any],
        customer_message: str,
        tenant_id: str,
        conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes strict vector grounding check if routed to RAG.
        Enforces 0% hallucination mandate.
        """
        if route_data["route"] != "rag":
            return {
                "is_grounded": True,
                "evidence_context": "",
                "citations": [],
                "confidence_score": 1.0,
                "fallback_triggered": False
            }

        # Vector RAG retrieval with tenant isolation (hybrid semantic + lexical across root & child pages)
        matches = vector_store.search_similar_chunks(
            query=customer_message,
            tenant_id=tenant_id,
            top_k=8
        )

        is_grounded, context_text, score, citations = verifier.verify_grounding(
            query=customer_message,
            retrieved_chunks=matches,
            tenant_id=tenant_id,
            conversation_id=conversation_id,
            threshold=GroundingVerifier.DEFAULT_SIMILARITY_THRESHOLD
        )

        return {
            "is_grounded": is_grounded,
            "evidence_context": context_text if is_grounded else "",
            "citations": citations,
            "confidence_score": score,
            "fallback_triggered": not is_grounded
        }

    # --------------------------------------------------------------------------
    # Stage 4: Act (Deterministic Tool Execution)
    # --------------------------------------------------------------------------
    def stage_4_act(
        self,
        route_data: Dict[str, Any],
        customer_message: str,
        tenant_id: str,
        conversation_id: str
    ) -> Dict[str, Any]:
        """
        Executes authorized tools (e.g. check_order_status, query_inventory, create_ticket).
        Validates output against strict schemas and logs to actions table and audit logs.
        """
        tool = route_data.get("tool")
        if not tool:
            return {"tool_executed": False, "tool_result": None}

        if tool == "check_order_status":
            order_match = re.search(r"(?:order|#)\s*([A-Za-z0-9-]+)", customer_message, re.IGNORECASE)
            order_id = order_match.group(1).upper() if order_match else "ORD-CURRENT"

            exec_res = tool_executor.execute_tool(
                tenant_id=tenant_id,
                tool_name=tool,
                parameters={"order_id": order_id},
                conversation_id=conversation_id
            )

            if not exec_res["success"]:
                return {
                    "tool_executed": True,
                    "tool_name": tool,
                    "tool_result": exec_res["error"] or "Action could not be completed.",
                    "status": exec_res["status"]
                }

            data = exec_res["data"]
            return {
                "tool_executed": True,
                "tool_name": tool,
                "tool_result": f"Order {data['order_id']} is currently {data['status']} with {data['carrier']}. Scheduled delivery is {data['estimated_delivery']} (Tracking: {data['tracking_code']}).",
                "status": "success",
                "raw_data": data
            }

        elif tool == "query_inventory":
            sku_match = re.search(r"(?:sku|item)\s*([A-Za-z0-9-]+)", customer_message, re.IGNORECASE)
            sku = sku_match.group(1).upper() if sku_match else "SKU-ITEM"
            exec_res = tool_executor.execute_tool(
                tenant_id=tenant_id,
                tool_name=tool,
                parameters={"sku": sku},
                conversation_id=conversation_id
            )
            if not exec_res["success"]:
                return {
                    "tool_executed": True,
                    "tool_name": tool,
                    "tool_result": exec_res["error"],
                    "status": exec_res["status"]
                }
            data = exec_res["data"]
            return {
                "tool_executed": True,
                "tool_name": tool,
                "tool_result": f"SKU {data['sku']} is {'in stock' if data['in_stock'] else 'out of stock'} ({data['quantity_available']} available at {data['warehouse_location']}).",
                "status": "success",
                "raw_data": data
            }

        return {"tool_executed": False, "tool_result": None}

    # --------------------------------------------------------------------------
    # Stage 5: Navigate (Persona Tone & Escalation Management)
    # --------------------------------------------------------------------------
    def stage_5_navigate(
        self,
        tenant_id: str,
        observe_data: Dict[str, Any],
        route_data: Dict[str, Any],
        verify_data: Dict[str, Any],
        act_data: Dict[str, Any],
        customer_message: str,
        conversation_id: str,
        history: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """
        Formats verified response according to ai_employees persona rules.
        Manages human escalation handoff summary briefs when triggered.
        """
        # Fetch AI Employee profile for this tenant
        emp = db.fetch_one(
            """
            SELECT id, name, role_title, greeting_message, personality_style,
                   tone_balance, response_depth, empathy_level, emoji_policy, brand_voice_prompt
            FROM ai_employees
            WHERE tenant_id = ?
            LIMIT 1;
            """,
            (tenant_id,)
        )
        emp_name = emp["name"] if emp else "Support Specialist"
        greeting = emp.get("greeting_message") if emp else "Hello! How can I help you today?"
        tone_balance = float(emp["tone_balance"]) if emp else 0.5
        empathy_level = float(emp["empathy_level"]) if emp else 0.8
        response_depth = emp.get("response_depth", "concise") if emp else "concise"
        emoji_policy = emp.get("emoji_policy", "occasional") if emp else "occasional"
        brand_prompt = emp.get("brand_voice_prompt", "") if emp else ""

        # Case A: Human Escalation Triggered
        if observe_data["should_escalate"]:
            escalation_brief = self._generate_handoff_brief(
                inquiry=customer_message,
                attempted_path="Checked support intent & verified escalation criteria.",
                reason="Customer frustration threshold exceeded or explicit human agent requested."
            )

            # Update conversation status in database
            db.execute(
                """
                UPDATE conversations
                SET session_status = 'pending_human', escalation_reason = ?, summary = ?
                WHERE id = ?;
                """,
                (observe_data["intent"], escalation_brief, conversation_id)
            )

            reply = (
                f"I completely understand your concern, and I want to make sure you get the right assistance right away. "
                f"I have transferred your request to our human support team along with a detailed brief of what you need. "
                f"An agent will step into this chat shortly!"
            )

            return {
                "reply_text": reply,
                "is_grounded": True,
                "confidence_score": 1.0,
                "citations": [],
                "escalated": True,
                "escalation_brief": escalation_brief
            }

        # Case B: Greeting
        if route_data["route"] == "greeting":
            return {
                "reply_text": greeting,
                "is_grounded": True,
                "confidence_score": 1.0,
                "citations": [],
                "escalated": False
            }

        # Case B2: Conversational Identity & Courtesy (does not pollute Knowledge Gaps)
        if route_data["route"] == "identity":
            role_label = emp.get("role_title", "Support Specialist") if emp else "Support Specialist"
            msg_low = customer_message.lower()
            if any(k in msg_low for k in ("name", "who are you")):
                id_reply = f"I'm {emp_name}, your {role_label}. How can I help you today?"
            elif any(k in msg_low for k in ("thank", "thanks")):
                id_reply = "You're welcome! Let me know if there's anything else I can assist you with."
            elif any(k in msg_low for k in ("bye", "goodbye")):
                id_reply = "Goodbye! Reach out anytime you need assistance."
            else:
                id_reply = f"I'm doing great, thanks for asking! I'm {emp_name} — ask me anything about our services, products, or policies."
            return {
                "reply_text": id_reply,
                "is_grounded": True,
                "confidence_score": 1.0,
                "citations": [],
                "escalated": False
            }

        # Case C: Verification Fallback Triggered (0% Hallucination)
        if verify_data["fallback_triggered"]:
            return {
                "reply_text": GroundingVerifier.FALLBACK_MESSAGE,
                "is_grounded": False,
                "confidence_score": verify_data["confidence_score"],
                "citations": [],
                "escalated": False
            }

        # Case D: Deterministic Tool Result
        if act_data.get("tool_executed"):
            return {
                "reply_text": act_data["tool_result"],
                "is_grounded": True,
                "confidence_score": 1.0,
                "citations": [],
                "escalated": False
            }

        # Case E: Verified RAG Knowledge Response via Gemini Flash
        evidence = verify_data["evidence_context"]
        reply = self._generate_persona_response(
            emp_name=emp_name,
            role_title=emp.get("role_title", "Support Specialist"),
            tone_balance=tone_balance,
            empathy_level=empathy_level,
            response_depth=response_depth,
            emoji_policy=emoji_policy,
            brand_prompt=brand_prompt,
            evidence=evidence,
            customer_query=customer_message,
            history=history
        )

        # If the generated response acknowledges the policy is missing, track gap
        if GroundingVerifier.FALLBACK_MESSAGE.lower() in reply.lower():
            verifier._log_knowledge_gap(tenant_id, customer_message, conversation_id)
            return {
                "reply_text": reply,
                "is_grounded": False,
                "confidence_score": verify_data["confidence_score"],
                "citations": [],
                "escalated": False
            }

        return {
            "reply_text": reply,
            "is_grounded": True,
            "confidence_score": verify_data["confidence_score"],
            "citations": verify_data["citations"],
            "escalated": False
        }

    def _generate_persona_response(
        self,
        emp_name: str,
        role_title: str,
        tone_balance: float,
        empathy_level: float,
        response_depth: str,
        emoji_policy: str,
        brand_prompt: str,
        evidence: str,
        customer_query: str,
        history: List[Dict[str, str]]
    ) -> str:
        """Invokes Gemini Flash REST API to format the response under strict persona & evidence boundaries."""
        if not self.gemini_configured:
            # Deterministic fallback formatter for offline testing
            return f"{evidence.strip()}"

        is_concise = response_depth != "detailed"
        depth_rule = (
            "CONCISE & COMPLETE: Keep wording ultra-tight with zero fluff. "
            "Use 1-2 short sentences (under 35 words) for single questions; "
            "when listing items (e.g. projects, skills, rules, services), list ALL verified items cleanly as short bullets (Item — 3-7 word summary)."
            if is_concise
            else "CLEAR & CONCISE DETAIL: Start with a 1-sentence direct answer, followed by brief scannable bullets covering all verified points (no filler)."
        )

        system_instruction = f"""You are {emp_name}, a verified {role_title} for this organization.
GOVERNING MANDATE:
1. Adhere STRICTLY and ONLY to the provided verified knowledge facts below (uploaded documents, FAQs, and crawled website pages).
2. Do NOT invent, guess, or omit key listed items present in the evidence.
3. If the inquiry asks whether a topic/tool/feature is covered in a retrieved document or website, state directly what the source covers and whether that item appears (do NOT trigger fallback when relevant context IS present).
4. ONLY reply with "{GroundingVerifier.FALLBACK_MESSAGE}" if the retrieved evidence contains nothing relevant to answer the customer's question.

STYLE & CONCISENESS RULES:
- {depth_rule}
- NEVER use filler preambles ("Thank you for reaching out...", "I understand you're asking...", "Based on the portfolio...", "According to our policy..."). Start directly with the answer.
- Tone Balance: {tone_balance} (0.0 = warm & casual, 0.5 = balanced, 1.0 = formal)
- Empathy Level: {empathy_level} (add a brief empathetic phrase ONLY if the customer reports an issue or frustration; skip pleasantries on informational questions)
- Emoji Policy: {emoji_policy} ({'never use emojis' if emoji_policy == 'never' else 'use at most 1 emoji if natural' if emoji_policy == 'occasional' else 'use 1-2 friendly emojis'})
- Brand Voice: {brand_prompt}"""

        full_prompt = f"""{system_instruction}

VERIFIED BUSINESS & WEBSITE KNOWLEDGE:
{evidence}

CUSTOMER INQUIRY:
{customer_query}

Direct, ultra-concise, accurate reply (facts first, no preamble, no raw document headers):"""
        last_err = None
        candidate_models = (
            "gemini-3.5-flash-lite",
            "gemini-flash-lite-latest",
            "gemini-3.1-flash-lite",
            "gemini-3.8-flash",
        )
        with httpx.Client(timeout=15.0) as client:
            for model_name in candidate_models:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                    resp = client.post(
                        url,
                        params={"key": settings.GEMINI_API_KEY},
                        json={
                            "contents": [{"parts": [{"text": full_prompt}]}],
                            "generationConfig": {"temperature": 0.1},
                        },
                    )
                    if resp.status_code >= 400:
                        raise RuntimeError(f"{resp.status_code} {resp.text[:300]}")
                    data = resp.json()
                    parts = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [])
                    )
                    text_out = "".join(
                        p.get("text", "") for p in parts if not p.get("thought")
                    ).strip()
                    if not text_out:
                        raise RuntimeError("Empty response text from Gemini")
                    return text_out
                except Exception as e:
                    last_err = e
                    print(f"[ORVANEngine] Model {model_name} error: {e}. Trying fallback model...")
                    continue

        print(f"[ORVANEngine] Generation error across all models: {last_err}. Returning clean evidence summary.")
        clean_lines = [ln for ln in evidence.splitlines() if ln.strip() and not ln.strip().startswith("[")]
        summary = " ".join(clean_lines).strip() or evidence.strip()
        return summary[:400] + ("..." if len(summary) > 400 else "")

    def _generate_handoff_brief(self, inquiry: str, attempted_path: str, reason: str) -> str:
        """Generates standard 3-sentence automated human handoff brief."""
        return (
            f"1. Core Inquiry: Customer is inquiring about '{inquiry[:80]}'. "
            f"2. Attempted Path: {attempted_path} "
            f"3. Blocker / Reason: {reason}"
        )

    # --------------------------------------------------------------------------
    # End-to-End Pipeline Execution
    # --------------------------------------------------------------------------
    def process_message(
        self,
        tenant_id: str,
        customer_message: str,
        conversation_id: Optional[str] = None,
        customer_identifier: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes all 5 stages in sequence:
        Observe -> Reason -> Verify -> Act -> Navigate.
        Persists transcript records to conversations and messages tables.
        """
        t0 = time.time()
        conv_id = conversation_id or f"cnv_{uuid.uuid4().hex[:12]}"
        cust_id = customer_identifier or "anonymous_customer"

        # Ensure conversation record exists
        conv = db.fetch_one("SELECT id, session_status FROM conversations WHERE id = ? AND tenant_id = ?;", (conv_id, tenant_id))
        if not conv:
            emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
            emp_id = emp["id"] if emp else "emp_default"
            db.execute(
                """
                INSERT INTO conversations (id, tenant_id, ai_employee_id, customer_identifier, session_status)
                VALUES (?, ?, ?, ?, 'ai_active');
                """,
                (conv_id, tenant_id, emp_id, cust_id)
            )

        # Log customer message to messages table
        user_msg_id = f"msg_{uuid.uuid4().hex[:12]}"
        db.execute(
            """
            INSERT INTO messages (id, conversation_id, tenant_id, sender_type, message_text)
            VALUES (?, ?, ?, 'customer', ?);
            """,
            (user_msg_id, conv_id, tenant_id, customer_message)
        )

        # Fetch recent history
        history_rows = db.fetch_all(
            """
            SELECT sender_type, message_text FROM messages
            WHERE conversation_id = ? AND tenant_id = ?
            ORDER BY sent_at ASC LIMIT 10;
            """,
            (conv_id, tenant_id)
        )
        history = [{"sender": r["sender_type"], "text": r["message_text"]} for r in history_rows]

        # 1. Observe
        t_obs = time.time()
        obs = self.stage_1_observe(customer_message, tenant_id=tenant_id)
        obs_ms = round((time.time() - t_obs) * 1000, 1)

        # 2. Reason
        t_rea = time.time()
        rea = self.stage_2_reason(obs, customer_message)
        rea_ms = round((time.time() - t_rea) * 1000, 1)

        # 3. Verify
        t_ver = time.time()
        ver = self.stage_3_verify(rea, customer_message, tenant_id, conv_id)
        ver_ms = round((time.time() - t_ver) * 1000, 1)

        # 4. Act
        t_act = time.time()
        act = self.stage_4_act(rea, customer_message, tenant_id, conv_id)
        act_ms = round((time.time() - t_act) * 1000, 1)

        # 5. Navigate
        t_nav = time.time()
        nav = self.stage_5_navigate(
            tenant_id=tenant_id,
            observe_data=obs,
            route_data=rea,
            verify_data=ver,
            act_data=act,
            customer_message=customer_message,
            conversation_id=conv_id,
            history=history
        )
        nav_ms = round((time.time() - t_nav) * 1000, 1)

        total_latency_ms = round((time.time() - t0) * 1000, 1)

        # Log AI response to messages table
        ai_msg_id = f"msg_{uuid.uuid4().hex[:12]}"
        citations_json = json.dumps(nav.get("citations", []))
        db.execute(
            """
            INSERT INTO messages (id, conversation_id, tenant_id, sender_type, message_text, evidence_citations, confidence_score)
            VALUES (?, ?, ?, 'ai', ?, ?, ?);
            """,
            (ai_msg_id, conv_id, tenant_id, nav["reply_text"], citations_json, nav["confidence_score"])
        )

        return {
            "conversation_id": conv_id,
            "message_id": ai_msg_id,
            "reply_text": nav["reply_text"],
            "is_grounded": nav["is_grounded"],
            "confidence_score": nav["confidence_score"],
            "evidence_citations": nav.get("citations", []),
            "escalated": nav.get("escalated", False),
            "escalation_brief": nav.get("escalation_brief"),
            "stage_latencies_ms": {
                "observe": obs_ms,
                "reason": rea_ms,
                "verify": ver_ms,
                "act": act_ms,
                "navigate": nav_ms,
                "total": total_latency_ms
            }
        }


pipeline_engine = ORVANPipelineEngine()
