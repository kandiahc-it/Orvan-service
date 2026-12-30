from difflib import SequenceMatcher
import hashlib
import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
import httpx
import lancedb
import numpy as np
from app.config import settings
from database.connection import db


class VectorStoreService:
    """
    Tenant-Isolated Serverless Vector RAG Engine supporting:
    1. Supabase pgvector (cloud Postgres REST/RPC when SUPABASE_* env vars are set)
    2. Local LanceDB fallback for offline development and automated test suites

    Guarantees that every vector write carries tenant metadata, every query
    enforces a strict tenant filter, and dynamic operational data (order tracking,
    inventory, PII) is hard-blocked by exclusion rules.
    """

    DIMENSION = 768

    # Exclusion rules: Hard-block indexing of real-time operational data or PII
    EXCLUSION_RULES = [
        (r"(?i)\border[-_ ]?(?:id|num|number)?\s*[:#]?\s*[A-Z0-9-]{6,20}\b", "Order Tracking / Logistics (Dynamic REST Only)"),
        (r"(?i)\b\d+\s+(?:units|items|pieces)\s+(?:in\s+stock|available)\b", "Real-Time Inventory Count (Live API Only)"),
        (r"\b(?:\d[ -]*?){13,16}\b", "Sensitive Payment / Credit Card PII"),
        (r"\b\d{3}-\d{2}-\d{4}\b", "Social Security Number PII")
    ]

    def __init__(self, db_path: Optional[str] = None):
        self.use_supabase = bool(db_path is None and settings.is_supabase_configured())
        self.supabase_url = settings.SUPABASE_URL
        self.supabase_key = settings.SUPABASE_SERVICE_ROLE_KEY

        if db_path:
            self.db_path = Path(db_path)
        else:
            self.db_path = Path(__file__).resolve().parent.parent / "database" / "lancedb_data"

        self.table_name = "knowledge_chunks"
        self._db = None
        self._table = None

    @property
    def active_backend(self) -> str:
        """Returns active vector backend identifier ('supabase' or 'lancedb')."""
        return "supabase" if self.use_supabase else "lancedb"

    def _get_or_create_table(self):
        if self._db is None:
            self.db_path.mkdir(parents=True, exist_ok=True)
            self._db = lancedb.connect(str(self.db_path))

        try:
            existing = self._db.list_tables() if hasattr(self._db, "list_tables") else self._db.table_names()
        except Exception:
            existing = self._db.table_names()
        if self.table_name in existing:
            return self._db.open_table(self.table_name)

        sample_data = [{
            "vector": [0.0] * self.DIMENSION,
            "vector_id": "init_seed_0",
            "tenant_id": "__system__",
            "ai_employee_id": "__system__",
            "document_id": "__system__",
            "chunk_id": "__system__",
            "text_content": "system seed",
            "access_scope": "internal",
            "created_at": int(time.time())
        }]
        return self._db.create_table(self.table_name, data=sample_data)

    @property
    def table(self):
        if self._table is None:
            self._table = self._get_or_create_table()
        return self._table

    def _supabase_headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        merged = {"Content-Type": "application/json"}
        if extra:
            merged.update(extra)
        return settings.build_supabase_headers(self.supabase_key, merged)

    @staticmethod
    def _format_pgvector(vector: List[float]) -> str:
        """Serializes a float embedding list into pgvector bracket notation."""
        return "[" + ",".join(f"{float(v):.8f}" for v in vector) + "]"

    @classmethod
    def check_exclusion_rules(cls, text: str) -> Optional[str]:
        """
        Evaluates text against embedding exclusion directives.
        Returns exclusion reason if triggered, or None if safe to index.
        """
        for pattern, reason in cls.EXCLUSION_RULES:
            if re.search(pattern, text):
                return reason
        return None

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generates 768-dimensional normalized embedding vector.
        Uses Google AI Studio (gemini-embedding-001 / gemini-embedding-2) when configured,
        or deterministic normalized semantic hash for offline/local test suites.
        """
        if settings.is_real_secret(settings.GEMINI_API_KEY):
            try:
                candidate_models = (
                    "gemini-embedding-001",
                    "gemini-embedding-2",
                )
                with httpx.Client(timeout=12.0) as client:
                    for model_name in candidate_models:
                        try:
                            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:embedContent"
                            resp = client.post(
                                url,
                                params={"key": settings.GEMINI_API_KEY},
                                json={
                                    "model": f"models/{model_name}",
                                    "content": {"parts": [{"text": text}]},
                                },
                            )
                            if resp.status_code >= 400:
                                continue
                            raw_vec = resp.json().get("embedding", {}).get("values", [])
                            if raw_vec:
                                if len(raw_vec) >= self.DIMENSION:
                                    vec = np.array(raw_vec[:self.DIMENSION], dtype=np.float32)
                                else:
                                    vec = np.zeros(self.DIMENSION, dtype=np.float32)
                                    vec[:len(raw_vec)] = raw_vec
                                norm = np.linalg.norm(vec)
                                return (vec / norm).tolist() if norm > 0 else vec.tolist()
                        except Exception:
                            continue
            except Exception as e:
                print(f"[VectorStore] Gemini embedding API call error: {e}. Falling back to local vectorizer.")

        return self._local_semantic_embedding(text)

    def _local_semantic_embedding(self, text: str) -> List[float]:
        """
        Generates deterministic normalized 768-dim float vector based on
        word stems and character n-grams for zero-dependency local testing.
        """
        vec = np.zeros(self.DIMENSION, dtype=np.float32)
        words = re.findall(r"\b[a-z0-9]+\b", text.lower())
        for i, word in enumerate(words):
            h = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
            vec[h % self.DIMENSION] += 1.0 / (1.0 + (i * 0.02))

            stem = word
            for suffix in ("s", "es", "ed", "ing", "ly", "tion", "ment"):
                if stem.endswith(suffix) and len(stem) > len(suffix) + 2:
                    stem = stem[:-len(suffix)]
                    break
            h_stem = int(hashlib.md5(stem.encode("utf-8")).hexdigest(), 16)
            vec[h_stem % self.DIMENSION] += 0.8

            for j in range(len(word) - 2):
                tri = word[j:j + 3]
                h_tri = int(hashlib.sha256(tri.encode("utf-8")).hexdigest(), 16)
                vec[h_tri % self.DIMENSION] += 0.25

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        else:
            vec[0] = 1.0
        return vec.tolist()

    def index_chunks(
        self,
        tenant_id: str,
        ai_employee_id: str,
        document_id: str,
        chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Embeds and indexes chunks into the active vector backend with strict tenant isolation.
        Filters out any chunks matching embedding exclusion rules.
        """
        records_to_insert = []
        indexed_results = []
        now_ts = int(time.time())

        for chunk in chunks:
            text = chunk["text_content"]
            chunk_id = chunk.get("chunk_id") or f"chk_{uuid.uuid4().hex[:12]}"
            vector_id = chunk.get("vector_id") or str(uuid.uuid4())

            exclusion_reason = self.check_exclusion_rules(text)
            if exclusion_reason:
                indexed_results.append({
                    "chunk_id": chunk_id,
                    "vector_id": None,
                    "status": "excluded",
                    "reason": exclusion_reason
                })
                continue

            vector = self.generate_embedding(text)
            records_to_insert.append({
                "vector": vector,
                "vector_id": vector_id,
                "tenant_id": tenant_id,
                "ai_employee_id": ai_employee_id,
                "document_id": document_id,
                "chunk_id": chunk_id,
                "text_content": text,
                "access_scope": chunk.get("access_scope", "public"),
                "created_at": now_ts
            })

            indexed_results.append({
                "chunk_id": chunk_id,
                "vector_id": vector_id,
                "status": "indexed",
                "reason": None
            })

        if not records_to_insert:
            return indexed_results

        if self.active_backend == "supabase":
            pg_rows = [
                {
                    "id": rec["chunk_id"],
                    "vector_id": rec["vector_id"],
                    "tenant_id": rec["tenant_id"],
                    "ai_employee_id": rec["ai_employee_id"],
                    "document_id": rec["document_id"],
                    "chunk_id": rec["chunk_id"],
                    "text_content": rec["text_content"],
                    "access_scope": rec["access_scope"],
                    "embedding": self._format_pgvector(rec["vector"]),
                    "created_at": rec["created_at"],
                }
                for rec in records_to_insert
            ]
            url = f"{self.supabase_url}/rest/v1/knowledge_chunks"
            headers = self._supabase_headers({"Prefer": "resolution=merge-duplicates,return=minimal"})
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, json=pg_rows, headers=headers)
                resp.raise_for_status()
        else:
            self.table.add(records_to_insert)

        return indexed_results

    STOPWORDS = {
        "a", "an", "and", "are", "as", "at", "be", "been", "by", "can", "could",
        "did", "do", "does", "done", "for", "from", "get", "had", "has", "have",
        "he", "her", "here", "his", "how", "i", "in", "into", "is", "it", "its",
        "me", "mention", "mentions", "my", "of", "on", "or", "our", "she", "should",
        "tell", "that", "the", "their", "them", "there", "these", "they", "this",
        "those", "to", "us", "was", "we", "were", "what", "whats", "when", "where",
        "which", "who", "why", "will", "with", "would", "you", "your",
        "all", "about", "any", "document", "page", "site", "website", "policy", "policies",
    }

    OVERVIEW_PATTERNS = (
        "what is this about", "what is the policy about", "whats is the policy about",
        "what are all", "all the projects", "all projects", "all services",
        "list all", "every project", "show all", "tell me everything",
        "summarize", "summary", "overview", "what does it cover", "what is in", "what is covered",
    )

    @classmethod
    def _extract_keywords(cls, query: str) -> List[str]:
        tokens = re.findall(r"[a-z0-9]+", query.lower())
        keywords = [t for t in tokens if len(t) >= 3 and t not in cls.STOPWORDS]
        return keywords or [t for t in tokens if len(t) >= 3]

    @classmethod
    def _compute_lexical_score(cls, keywords: List[str], chunk_text: str) -> float:
        """
        Computes keyword + lightweight typo-resilient match score in [0.0, 1.0].
        """
        if not keywords or not chunk_text:
            return 0.0

        text_lower = chunk_text.lower()
        chunk_tokens = set(re.findall(r"[a-z0-9]{3,}", text_lower))
        matched = 0.0

        for kw in keywords:
            if kw in chunk_tokens or kw in text_lower:
                matched += 1.0
                continue
            # Handle simple plural/stem or minor user typos (e.g. 'poprtfolio' -> 'portfolio')
            best_fuzzy = 0.0
            if len(kw) >= 5:
                for ct in chunk_tokens:
                    if abs(len(ct) - len(kw)) <= 2 and ct[0] == kw[0]:
                        ratio = SequenceMatcher(None, kw, ct).ratio()
                        if ratio >= 0.80 and ratio > best_fuzzy:
                            best_fuzzy = ratio
            if best_fuzzy > 0:
                matched += 0.85

        return min(1.0, matched / len(keywords))

    def search_similar_chunks(
        self,
        query: str,
        tenant_id: str,
        top_k: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Hybrid Retriever combining vector similarity (Supabase pgvector or LanceDB)
        with tenant-isolated lexical & typo-resilient keyword scoring.
        Queries for Tenant A remain strictly isolated from Tenant B.
        """
        query_vector = self.generate_embedding(query)
        candidate_k = max(8, top_k * 2)

        vector_matches = []
        if self.active_backend == "supabase":
            try:
                url = f"{self.supabase_url}/rest/v1/rpc/match_knowledge_chunks"
                payload = {
                    "query_embedding": self._format_pgvector(query_vector),
                    "filter_tenant_id": tenant_id,
                    "match_count": candidate_k,
                }
                with httpx.Client(timeout=20.0) as client:
                    resp = client.post(url, json=payload, headers=self._supabase_headers())
                    resp.raise_for_status()
                    results = resp.json() or []

                for r in results:
                    similarity = round(max(0.0, min(1.0, float(r.get("similarity", 0.0)))), 4)
                    distance = round(max(0.0, (1.0 - similarity) * 2.0), 4)
                    vector_matches.append({
                        "chunk_id": r["chunk_id"],
                        "vector_id": r["vector_id"],
                        "document_id": r["document_id"],
                        "text_content": r["text_content"],
                        "access_scope": r.get("access_scope", "public"),
                        "similarity_score": similarity,
                        "distance": distance,
                    })
            except Exception as e:
                print(f"[VectorStore] Supabase pgvector unreachable ({e}). Falling back to Turso lexical search.")
        else:
            results = (
                self.table.search(query_vector)
                .where(f"tenant_id = '{tenant_id}'")
                .limit(candidate_k)
                .to_list()
            )
            for r in results:
                distance = float(r.get("_distance", 2.0))
                similarity = round(max(0.0, min(1.0, 1.0 - (distance / 2.0))), 4)
                vector_matches.append({
                    "chunk_id": r["chunk_id"],
                    "vector_id": r["vector_id"],
                    "document_id": r["document_id"],
                    "text_content": r["text_content"],
                    "access_scope": r["access_scope"],
                    "similarity_score": similarity,
                    "distance": distance,
                })

        # Merge & rescore with tenant-isolated lexical matching from document_chunks
        keywords = self._extract_keywords(query)
        query_lower = query.lower()
        is_overview = any(pat in query_lower for pat in self.OVERVIEW_PATTERNS)

        candidates_by_id: Dict[str, Dict[str, Any]] = {}
        for m in vector_matches:
            vec_sim = m["similarity_score"]
            lex_ratio = self._compute_lexical_score(keywords, m["text_content"])
            blended = max(vec_sim, min(0.95, 0.72 * vec_sim + 0.35 * lex_ratio)) if lex_ratio > 0 else vec_sim
            m["similarity_score"] = round(blended, 4)
            candidates_by_id[m["chunk_id"]] = m

        # Scan tenant's relational chunks to catch exact keyword hits or overview lead chunks
        # (never inserts cross-tenant rows because WHERE tenant_id = ? is enforced)
        try:
            tenant_chunks = db.fetch_all(
                "SELECT id, document_id, vector_id, chunk_index, text_content, access_scope "
                "FROM document_chunks WHERE tenant_id = ?;",
                (tenant_id,),
            )
        except Exception:
            tenant_chunks = []

        for row in tenant_chunks:
            cid = row["id"]
            lex_ratio = self._compute_lexical_score(keywords, row["text_content"])
            is_lead_intro = is_overview and row.get("chunk_index", 0) == 0

            if cid in candidates_by_id:
                if is_lead_intro and candidates_by_id[cid]["similarity_score"] < 0.65:
                    candidates_by_id[cid]["similarity_score"] = round(
                        max(candidates_by_id[cid]["similarity_score"], 0.62), 4
                    )
                continue

            if lex_ratio >= 0.34 or is_lead_intro:
                lex_conf = 0.52 + (0.34 * lex_ratio) if lex_ratio > 0 else 0.58
                sim_val = round(min(0.88, lex_conf), 4)
                candidates_by_id[cid] = {
                    "chunk_id": cid,
                    "vector_id": row["vector_id"],
                    "document_id": row["document_id"],
                    "text_content": row["text_content"],
                    "access_scope": row.get("access_scope", "public"),
                    "similarity_score": sim_val,
                    "distance": round(max(0.0, (1.0 - sim_val) * 2.0), 4),
                }

        ranked = sorted(candidates_by_id.values(), key=lambda x: x["similarity_score"], reverse=True)

        # For list/overview inquiries with a strong primary document match, include sibling
        # chunks from that same tenant document (e.g. root + /projects child chunks)
        wants_comprehensive_list = is_overview or bool(re.search(r"\b(all|every|list|projects|services|skills|features)\b", query_lower))
        if ranked and ranked[0]["similarity_score"] >= 0.65 and wants_comprehensive_list and tenant_chunks:
            top_doc_id = ranked[0]["document_id"]
            sibling_rows = [
                r for r in sorted(tenant_chunks, key=lambda x: x.get("chunk_index", 0))
                if r["document_id"] == top_doc_id and r["id"] not in candidates_by_id
            ]
            for row in sibling_rows:
                ranked.append({
                    "chunk_id": row["id"],
                    "vector_id": row["vector_id"],
                    "document_id": row["document_id"],
                    "text_content": row["text_content"],
                    "access_scope": row.get("access_scope", "public"),
                    "similarity_score": 0.62,
                    "distance": 0.76,
                })
            # Cap safely so multi-page small/medium docs fit completely while keeping top relevance order
            return ranked[:max(top_k, 10)]

        return ranked[:top_k]

    def delete_document_vectors(self, tenant_id: str, document_id: str) -> None:
        """Removes all vectors belonging to a document under the specified tenant."""
        if self.active_backend == "supabase":
            url = f"{self.supabase_url}/rest/v1/knowledge_chunks"
            params = {
                "tenant_id": f"eq.{tenant_id}",
                "document_id": f"eq.{document_id}",
            }
            with httpx.Client(timeout=20.0) as client:
                resp = client.delete(url, params=params, headers=self._supabase_headers())
                if resp.status_code not in (200, 204, 404):
                    resp.raise_for_status()
            return

        self.table.delete(f"tenant_id = '{tenant_id}' AND document_id = '{document_id}'")


vector_store = VectorStoreService()
