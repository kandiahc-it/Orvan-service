import uuid
from typing import Any, Dict, List, Optional, Tuple
from database.connection import db

class GroundingVerifier:
    """
    Stage 3 Grounding & Zero-Hallucination Fallback Verifier.
    Enforces the platform's core mandate:
    If the system lacks authoritative, retrieved evidence above the confidence
    threshold, it bypasses generation completely and returns the deterministic
    verified fallback message, logging the query to knowledge_feedback.
    """

    DEFAULT_SIMILARITY_THRESHOLD = 0.55
    FALLBACK_MESSAGE = "I don't have that information in our current store policies."

    @classmethod
    def verify_grounding(
        cls,
        query: str,
        retrieved_chunks: List[Dict[str, Any]],
        tenant_id: str,
        conversation_id: Optional[str] = None,
        threshold: float = DEFAULT_SIMILARITY_THRESHOLD
    ) -> Tuple[bool, str, float, List[str]]:
        """
        Evaluates retrieved chunks for relevance and factual sufficiency:
        Returns:
            is_grounded (bool): True if verified evidence exceeds threshold
            response_text (str): Grounded context or fallback message
            confidence_score (float): Maximum similarity score of evidence
            cited_chunk_ids (list): IDs of verified source chunks used
        """
        if not retrieved_chunks:
            cls._log_knowledge_gap(tenant_id, query, conversation_id)
            return False, cls.FALLBACK_MESSAGE, 0.0, []

        top_match = retrieved_chunks[0]
        max_score = top_match.get("similarity_score", 0.0)

        # Check if highest score satisfies grounding threshold
        if max_score < threshold:
            cls._log_knowledge_gap(tenant_id, query, conversation_id)
            return False, cls.FALLBACK_MESSAGE, max_score, []

        # Filter chunks that satisfy threshold
        qualifying_chunks = [
            c for c in retrieved_chunks if c.get("similarity_score", 0.0) >= threshold
        ]

        if not qualifying_chunks:
            cls._log_knowledge_gap(tenant_id, query, conversation_id)
            return False, cls.FALLBACK_MESSAGE, max_score, []

        cited_ids = [c["chunk_id"] for c in qualifying_chunks]
        context_body = "\n\n".join([c["text_content"] for c in qualifying_chunks])

        return True, context_body, max_score, cited_ids

    @classmethod
    def _log_knowledge_gap(
        cls,
        tenant_id: str,
        query: str,
        conversation_id: Optional[str] = None
    ) -> None:
        """Commits ungrounded / missing inquiry into knowledge_feedback backlog."""
        feedback_id = f"fbk_{uuid.uuid4().hex[:12]}"
        conv_id = conversation_id or f"cnv_untracked_{uuid.uuid4().hex[:8]}"

        try:
            # Check if conversation exists, if not create dummy entry if foreign key needed
            if conversation_id:
                conv = db.fetch_one("SELECT id FROM conversations WHERE id = ?;", (conversation_id,))
                if not conv:
                    emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
                    emp_id = emp["id"] if emp else "system"
                    db.execute(
                        "INSERT INTO conversations (id, tenant_id, ai_employee_id) VALUES (?, ?, ?);",
                        (conversation_id, tenant_id, emp_id)
                    )

            db.execute(
                """
                INSERT INTO knowledge_feedback (id, tenant_id, conversation_id, unanswered_question, assigned_status)
                VALUES (?, ?, ?, ?, 'backlog');
                """,
                (feedback_id, tenant_id, conv_id, query)
            )
        except Exception as e:
            # Fallback for logging exceptions
            print(f"[GroundingVerifier] Knowledge gap logging notice: {e}")


verifier = GroundingVerifier()
