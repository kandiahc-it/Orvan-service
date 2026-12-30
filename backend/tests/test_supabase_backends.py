import json
import httpx
from services.storage import R2StorageService
from services.vector_store import VectorStoreService


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, content=b"", text=""):
        self.status_code = status_code
        self._json = json_data
        self.content = content
        self.text = text or (json.dumps(json_data) if json_data is not None else "")

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}",
                request=httpx.Request("GET", "https://example.supabase.co"),
                response=httpx.Response(self.status_code),
            )


def test_supabase_storage_backend_operations(monkeypatch):
    """Verifies Supabase Storage upload, download, signed URL, and delete REST calls."""
    calls = []

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, url, content=None, json=None, headers=None):
            calls.append(("POST", url, content, json, headers))
            if url.endswith("/object/sign/orvan-knowledge-docs/tenants/t1/e1/test.pdf") or "/object/sign/" in url:
                return _FakeResponse(200, json_data={"signedURL": "/object/sign/orvan-knowledge-docs/file?token=abc"})
            return _FakeResponse(200, json_data={"Key": "ok"})

        def get(self, url, headers=None):
            calls.append(("GET", url, headers))
            return _FakeResponse(200, content=b"%PDF-mock-bytes")

        def request(self, method, url, json=None, headers=None):
            calls.append((method, url, json, headers))
            return _FakeResponse(200, json_data=[])

    monkeypatch.setattr("services.storage.httpx.Client", _FakeClient)

    svc = R2StorageService()
    svc.use_supabase = True
    svc.use_r2 = False
    svc.is_configured = True
    svc.supabase_url = "https://proj.supabase.co"
    svc.supabase_key = "sb_secret_test_key"
    svc.supabase_bucket = "orvan-knowledge-docs"

    assert svc.active_backend == "supabase"

    key, _ = svc.upload_file(b"%PDF-mock-bytes", "ten_1", "emp_1", "policy doc.pdf", "application/pdf")
    assert key.startswith("tenants/ten_1/emp_1/")
    assert key.endswith("/policy_doc.pdf")
    assert calls[-1][0] == "POST"
    assert "/storage/v1/object/orvan-knowledge-docs/" in calls[-1][1]
    assert calls[-1][4]["apikey"] == "sb_secret_test_key"
    assert "Authorization" not in calls[-1][4]

    downloaded = svc.get_file_bytes(key)
    assert downloaded == b"%PDF-mock-bytes"

    signed = svc.generate_signed_url(key, expiration_seconds=600)
    assert signed == "https://proj.supabase.co/storage/v1/object/sign/orvan-knowledge-docs/file?token=abc"

    svc.delete_file(key)
    assert calls[-1][0] == "DELETE"
    assert calls[-1][2] == {"prefixes": [key]}


def test_supabase_pgvector_index_search_and_delete(monkeypatch):
    """Verifies Supabase pgvector indexing, tenant-scoped RPC search, and delete."""
    calls = []

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, url, json=None, headers=None):
            calls.append(("POST", url, json, headers))
            if url.endswith("/rpc/match_knowledge_chunks"):
                assert json["filter_tenant_id"] == "ten_alpha"
                assert json["query_embedding"].startswith("[")
                return _FakeResponse(
                    200,
                    json_data=[
                        {
                            "chunk_id": "chk_1",
                            "vector_id": "vec_1",
                            "document_id": "doc_1",
                            "text_content": "30-day return policy applies.",
                            "access_scope": "public",
                            "similarity": 0.8842,
                        }
                    ],
                )
            return _FakeResponse(201, json_data=[])

        def delete(self, url, params=None, headers=None):
            calls.append(("DELETE", url, params, headers))
            return _FakeResponse(204)

    monkeypatch.setattr("services.vector_store.httpx.Client", _FakeClient)

    vs = VectorStoreService()
    vs.use_supabase = True
    vs.supabase_url = "https://proj.supabase.co"
    vs.supabase_key = "sb_secret_test_key"

    assert vs.active_backend == "supabase"

    # Avoid network calls inside generate_embedding for unit test
    monkeypatch.setattr(vs, "generate_embedding", lambda txt: [0.1] * 768)

    res = vs.index_chunks(
        tenant_id="ten_alpha",
        ai_employee_id="emp_1",
        document_id="doc_1",
        chunks=[{"chunk_id": "chk_1", "vector_id": "vec_1", "text_content": "30-day return policy applies."}],
    )
    assert res[0]["status"] == "indexed"
    assert calls[-1][0] == "POST"
    assert calls[-1][1] == "https://proj.supabase.co/rest/v1/knowledge_chunks"
    assert calls[-1][2][0]["tenant_id"] == "ten_alpha"
    assert calls[-1][2][0]["embedding"].startswith("[0.10000000,")

    matches = vs.search_similar_chunks("return policy", tenant_id="ten_alpha", top_k=4)
    assert len(matches) == 1
    assert matches[0]["chunk_id"] == "chk_1"
    assert matches[0]["similarity_score"] >= 0.8842

    vs.delete_document_vectors("ten_alpha", "doc_1")
    assert calls[-1][0] == "DELETE"
    assert calls[-1][2] == {"tenant_id": "eq.ten_alpha", "document_id": "eq.doc_1"}
