"""
One-time migration script to sync existing local files (storage/r2_mock)
and Turso document_chunks into Supabase Storage + Supabase pgvector.

Prerequisites:
1. Run `backend/database/supabase_setup.sql` in Supabase Dashboard -> SQL Editor.
2. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in `backend/.env`.
3. Run: `python backend/scripts/migrate_to_supabase.py`
"""
import mimetypes
import sys
from pathlib import Path
from urllib.parse import quote
import httpx

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.config import settings
from database.connection import db
from services.storage import storage_service
from services.vector_store import vector_store


def migrate_to_supabase() -> None:
    if not settings.is_supabase_configured():
        print("[ERROR] SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be configured in backend/.env.")
        sys.exit(1)

    print(f"[*] Target Supabase Project: {settings.SUPABASE_URL}")
    print(f"[*] Target Storage Bucket  : {settings.SUPABASE_STORAGE_BUCKET}")

    # 1. Verify / create storage bucket
    storage_service._ensure_supabase_bucket()
    print("[+] Verified private Supabase Storage bucket.")

    # 2. Verify pgvector table + RPC exists
    with httpx.Client(timeout=15.0) as client:
        check = client.get(
            f"{settings.SUPABASE_URL}/rest/v1/knowledge_chunks?select=id&limit=1",
            headers=vector_store._supabase_headers(),
        )
        if check.status_code >= 400:
            print(
                f"[ERROR] Supabase table 'knowledge_chunks' not ready (HTTP {check.status_code}). "
                "Please run backend/database/supabase_setup.sql in Supabase SQL Editor first."
            )
            sys.exit(1)
    print("[+] Verified Supabase pgvector 'knowledge_chunks' table.")

    # 3. Upload local raw files from r2_mock -> Supabase Storage
    local_root = backend_dir / "storage" / "r2_mock"
    docs = db.fetch_all(
        "SELECT id, tenant_id, ai_employee_id, file_key, title FROM documents;"
    )
    uploaded_files = 0
    for doc in docs:
        file_key = doc.get("file_key")
        if not file_key:
            continue
        local_file = local_root / file_key
        if not local_file.exists():
            continue

        content_type = mimetypes.guess_type(str(local_file))[0] or "application/octet-stream"
        file_bytes = local_file.read_bytes()
        encoded_key = quote(file_key.lstrip("/"), safe="/")
        url = f"{settings.SUPABASE_URL}/storage/v1/object/{settings.SUPABASE_STORAGE_BUCKET}/{encoded_key}"

        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                url,
                content=file_bytes,
                headers=storage_service._supabase_headers({
                    "Content-Type": content_type,
                    "x-upsert": "true",
                }),
            )
            resp.raise_for_status()
        uploaded_files += 1
        print(f"    [File] Uploaded {file_key} ({len(file_bytes)} bytes)")

    # 4. Index all Turso document chunks into Supabase pgvector
    chunks = db.fetch_all(
        """
        SELECT dc.id, dc.tenant_id, dc.document_id, dc.vector_id,
               dc.text_content, dc.access_scope, d.ai_employee_id
        FROM document_chunks dc
        JOIN documents d ON dc.document_id = d.id;
        """
    )

    by_doc = {}
    for c in chunks:
        key = (c["tenant_id"], c["ai_employee_id"], c["document_id"])
        by_doc.setdefault(key, []).append({
            "chunk_id": c["id"],
            "vector_id": c["vector_id"],
            "text_content": c["text_content"],
            "access_scope": c.get("access_scope", "public"),
        })

    indexed_chunks = 0
    for (tenant_id, emp_id, doc_id), chunk_list in by_doc.items():
        res = vector_store.index_chunks(tenant_id, emp_id, doc_id, chunk_list)
        indexed_chunks += sum(1 for item in res if item["status"] == "indexed")
        print(f"    [Vectors] Indexed {len(chunk_list)} chunk(s) for doc {doc_id} (tenant {tenant_id})")

    print(f"\n[SUCCESS] Migration complete: {uploaded_files} file(s) uploaded, {indexed_chunks} vector chunk(s) synced to Supabase.")


if __name__ == "__main__":
    migrate_to_supabase()
