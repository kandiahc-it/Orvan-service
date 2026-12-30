import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, HttpUrl
import httpx

from core.auth import get_current_tenant_id, get_current_user
from database.connection import db
from orchestrator.verify import GroundingVerifier, verifier
from services.chunking import DocumentChunker, chunker
from services.crawler import web_crawler
from services.storage import R2StorageService, storage_service
from services.vector_store import VectorStoreService, vector_store

router = APIRouter(prefix="/documents", tags=["Knowledge & Document Ingestion"])

# ------------------------------------------------------------------------------
# Request & Response Schemas
# ------------------------------------------------------------------------------
class IngestUrlRequest(BaseModel):
    url: str
    title: Optional[str] = None
    crawl_subpages: bool = True
    max_pages: int = 12

class IngestTextRequest(BaseModel):
    title: str
    content: str
    source_type: str = "manual_faq"

class QueryKnowledgeRequest(BaseModel):
    query: str
    threshold: Optional[float] = 0.55

class DocumentResponse(BaseModel):
    id: str
    tenant_id: str
    ai_employee_id: str
    source_type: str
    source_url: Optional[str] = None
    file_key: Optional[str] = None
    title: str
    content_hash: str
    status: str
    chunk_count: int = 0
    created_at: Optional[str] = None

# ------------------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------------------
@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(get_current_user)
):
    """
    Ingests document (.pdf, .csv, .docx, .txt):
    1. Reads bytes & computes SHA-256 content_hash.
    2. Uploads to Cloudflare R2 bucket.
    3. Parses & chunks text with section headers.
    4. Indexes vectors into LanceDB with mandatory tenant_id payload.
    5. Commits metadata to documents and document_chunks tables.
    """
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    content_hash = storage_service.compute_content_hash(file_bytes)
    doc_title = title or file.filename or "Untitled Document"

    # Get active AI employee for this tenant
    emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
    ai_emp_id = emp["id"] if emp else "emp_default"

    # Check for duplicate document
    existing = db.fetch_one(
        "SELECT id, status FROM documents WHERE tenant_id = ? AND content_hash = ?;",
        (tenant_id, content_hash)
    )
    if existing:
        return get_document_details(existing["id"], tenant_id)

    doc_id = f"doc_{uuid.uuid4().hex[:12]}"
    file_ext = (file.filename or "").split(".")[-1].lower()
    source_type = "pdf" if file_ext == "pdf" else "csv" if file_ext == "csv" else "docx" if file_ext in ("docx", "doc") else "txt"

    # 1. Upload to Cloudflare R2
    file_key, _ = storage_service.upload_file(
        file_bytes=file_bytes,
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        filename=file.filename or f"{doc_id}.{file_ext}",
        content_type=file.content_type or "application/octet-stream"
    )

    # 2. Record initial document status 'pending'
    db.execute(
        """
        INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, file_key, title, content_hash, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending');
        """,
        (doc_id, tenant_id, ai_emp_id, source_type, file_key, doc_title, content_hash)
    )

    # 3. Parse & sanitize text
    parsed_text = chunker.parse_document(file_bytes, file.filename or "file.txt")
    chunks = chunker.chunk_text(parsed_text, document_title=doc_title)

    # 4. Commit chunks to document_chunks table & vector store
    chunks_for_vector = []
    for c in chunks:
        chunk_id = f"chk_{uuid.uuid4().hex[:12]}"
        vector_id = str(uuid.uuid4())
        
        db.execute(
            """
            INSERT INTO document_chunks (id, tenant_id, document_id, vector_id, chunk_index, token_count, text_content, access_scope)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'public');
            """,
            (chunk_id, tenant_id, doc_id, vector_id, c["chunk_index"], c["token_count"], c["text_content"])
        )

        chunks_for_vector.append({
            "chunk_id": chunk_id,
            "vector_id": vector_id,
            "text_content": c["text_content"],
            "access_scope": "public"
        })

    # 5. Index into LanceDB with tenant filter
    vector_store.index_chunks(
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        document_id=doc_id,
        chunks=chunks_for_vector
    )

    # 6. Mark document status 'indexed'
    db.execute("UPDATE documents SET status = 'indexed' WHERE id = ?;", (doc_id,))

    # 7. Audit log
    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'ingest', 'document', ?);
        """,
        (f"aud_{uuid.uuid4().hex[:8]}", tenant_id, user["id"], f'{{"doc_id": "{doc_id}", "chunks": {len(chunks)}}}')
    )

    return DocumentResponse(
        id=doc_id,
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        source_type=source_type,
        file_key=file_key,
        title=doc_title,
        content_hash=content_hash,
        status="indexed",
        chunk_count=len(chunks)
    )

@router.post("/url", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def ingest_web_url(
    payload: IngestUrlRequest,
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(get_current_user)
):
    """
    Crawls website URL (supporting both static HTML and JS-rendered SPAs plus
    internal subpages) and ingests the full content into multi-tenant RAG index.
    Replaces any prior crawl of the exact same URL for this tenant.
    """
    try:
        crawl_res = await web_crawler.crawl_website(
            payload.url,
            max_pages=max(1, min(20, payload.max_pages)),
            crawl_subpages=payload.crawl_subpages,
        )
        normalized_url = crawl_res["url"]
        parsed_text = crawl_res["content"]
        discovered_title = crawl_res["title"]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch content from URL: {e}")

    if not parsed_text or len(parsed_text) < 20:
        raise HTTPException(status_code=400, detail="Could not extract readable semantic text from page.")

    # Remove stale previous crawl of the exact same URL so outdated chunks don't linger
    existing_url_docs = db.fetch_all(
        "SELECT id, file_key FROM documents WHERE tenant_id = ? AND source_type = 'website_crawler' AND (source_url = ? OR source_url = ?);",
        (tenant_id, payload.url, normalized_url)
    )
    for old_doc in existing_url_docs:
        vector_store.delete_document_vectors(tenant_id, old_doc["id"])
        if old_doc.get("file_key"):
            try:
                storage_service.delete_file(old_doc["file_key"])
            except Exception:
                pass
        db.execute("DELETE FROM documents WHERE id = ? AND tenant_id = ?;", (old_doc["id"], tenant_id))

    doc_title = (payload.title or discovered_title or normalized_url)[:120]
    doc_bytes = parsed_text.encode("utf-8")
    content_hash = storage_service.compute_content_hash(doc_bytes)

    emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
    ai_emp_id = emp["id"] if emp else "emp_default"

    doc_id = f"doc_{uuid.uuid4().hex[:12]}"

    file_key, _ = storage_service.upload_file(
        file_bytes=doc_bytes,
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        filename=f"web_{doc_id}.txt",
        content_type="text/plain"
    )

    db.execute(
        """
        INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, source_url, file_key, title, content_hash, status)
        VALUES (?, ?, ?, 'website_crawler', ?, ?, ?, ?, 'indexed');
        """,
        (doc_id, tenant_id, ai_emp_id, normalized_url, file_key, doc_title, content_hash)
    )

    chunks = chunker.chunk_text(parsed_text, document_title=doc_title)
    chunks_for_vector = []

    for c in chunks:
        chunk_id = f"chk_{uuid.uuid4().hex[:12]}"
        vector_id = str(uuid.uuid4())
        db.execute(
            """
            INSERT INTO document_chunks (id, tenant_id, document_id, vector_id, chunk_index, token_count, text_content, access_scope)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'public');
            """,
            (chunk_id, tenant_id, doc_id, vector_id, c["chunk_index"], c["token_count"], c["text_content"])
        )
        chunks_for_vector.append({
            "chunk_id": chunk_id,
            "vector_id": vector_id,
            "text_content": c["text_content"],
            "access_scope": "public"
        })

    vector_store.index_chunks(tenant_id, ai_emp_id, doc_id, chunks_for_vector)

    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'ingest', 'website_crawler', ?);
        """,
        (
            f"aud_{uuid.uuid4().hex[:12]}",
            tenant_id,
            user["id"],
            f'{{"doc_id": "{doc_id}", "url": "{normalized_url}", "pages": {crawl_res["pages_crawled"]}, "chunks": {len(chunks)}}}'
        )
    )

    return DocumentResponse(
        id=doc_id,
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        source_type="website_crawler",
        source_url=normalized_url,
        file_key=file_key,
        title=doc_title,
        content_hash=content_hash,
        status="indexed",
        chunk_count=len(chunks)
    )

@router.post("/text", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def ingest_text_policy(
    payload: IngestTextRequest,
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(get_current_user)
):
    """Direct manual entry of FAQ or business policy text."""
    doc_bytes = payload.content.encode("utf-8")
    content_hash = storage_service.compute_content_hash(doc_bytes)

    emp = db.fetch_one("SELECT id FROM ai_employees WHERE tenant_id = ? LIMIT 1;", (tenant_id,))
    ai_emp_id = emp["id"] if emp else "emp_default"
    doc_id = f"doc_{uuid.uuid4().hex[:12]}"

    file_key, _ = storage_service.upload_file(
        file_bytes=doc_bytes,
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        filename=f"faq_{doc_id}.txt",
        content_type="text/plain"
    )

    db.execute(
        """
        INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, file_key, title, content_hash, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'indexed');
        """,
        (doc_id, tenant_id, ai_emp_id, payload.source_type, file_key, payload.title, content_hash)
    )

    chunks = chunker.chunk_text(payload.content, document_title=payload.title)
    chunks_for_vector = []
    for c in chunks:
        chunk_id = f"chk_{uuid.uuid4().hex[:12]}"
        vector_id = str(uuid.uuid4())
        db.execute(
            """
            INSERT INTO document_chunks (id, tenant_id, document_id, vector_id, chunk_index, token_count, text_content, access_scope)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'public');
            """,
            (chunk_id, tenant_id, doc_id, vector_id, c["chunk_index"], c["token_count"], c["text_content"])
        )
        chunks_for_vector.append({
            "chunk_id": chunk_id,
            "vector_id": vector_id,
            "text_content": c["text_content"],
            "access_scope": "public"
        })

    vector_store.index_chunks(tenant_id, ai_emp_id, doc_id, chunks_for_vector)

    return DocumentResponse(
        id=doc_id,
        tenant_id=tenant_id,
        ai_employee_id=ai_emp_id,
        source_type=payload.source_type,
        file_key=file_key,
        title=payload.title,
        content_hash=content_hash,
        status="indexed",
        chunk_count=len(chunks)
    )

@router.get("", response_model=List[DocumentResponse])
def list_documents(tenant_id: str = Depends(get_current_tenant_id)):
    """List all ingested documents for the authenticated tenant."""
    rows = db.fetch_all(
        """
        SELECT d.id, d.tenant_id, d.ai_employee_id, d.source_type, d.source_url,
               d.file_key, d.title, d.content_hash, d.status, d.created_at,
               (SELECT COUNT(*) FROM document_chunks dc WHERE dc.document_id = d.id) AS chunk_count
        FROM documents d
        WHERE d.tenant_id = ?
        ORDER BY d.created_at DESC;
        """,
        (tenant_id,)
    )
    return [
        DocumentResponse(
            id=r["id"],
            tenant_id=r["tenant_id"],
            ai_employee_id=r["ai_employee_id"],
            source_type=r["source_type"],
            source_url=r.get("source_url"),
            file_key=r.get("file_key"),
            title=r["title"],
            content_hash=r["content_hash"],
            status=r["status"],
            chunk_count=r["chunk_count"],
            created_at=str(r["created_at"]) if r.get("created_at") else None
        )
        for r in rows
    ]

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    user: dict = Depends(get_current_user)
):
    """Deletes document, cascading its chunks, vector store rows, and R2 object."""
    doc = db.fetch_one(
        "SELECT id, file_key FROM documents WHERE id = ? AND tenant_id = ?;",
        (document_id, tenant_id)
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # 1. Delete vector records
    vector_store.delete_document_vectors(tenant_id, document_id)

    # 2. Delete storage file
    if doc.get("file_key"):
        storage_service.delete_file(doc["file_key"])

    # 3. Delete database record (cascades to document_chunks)
    db.execute("DELETE FROM documents WHERE id = ? AND tenant_id = ?;", (document_id, tenant_id))

    return {"status": "success", "message": f"Document '{document_id}' successfully removed."}

@router.post("/query")
def query_knowledge_base(
    payload: QueryKnowledgeRequest,
    tenant_id: str = Depends(get_current_tenant_id)
):
    """
    Executes the tenant-isolated Vector RAG retrieval + Zero-Hallucination verification:
    1. Mandatory tenant filter: searches only chunks owned by this tenant.
    2. Runs GroundingVerifier: if evidence is below threshold or absent, bypasses generation
       and returns the verified fallback ("I don't have that information...").
    """
    matches = vector_store.search_similar_chunks(
        query=payload.query,
        tenant_id=tenant_id,
        top_k=4
    )

    is_grounded, response_text, score, citations = verifier.verify_grounding(
        query=payload.query,
        retrieved_chunks=matches,
        tenant_id=tenant_id,
        threshold=payload.threshold if payload.threshold is not None else GroundingVerifier.DEFAULT_SIMILARITY_THRESHOLD
    )

    return {
        "tenant_id": tenant_id,
        "query": payload.query,
        "is_grounded": is_grounded,
        "confidence_score": score,
        "evidence_citations": citations,
        "response_text": response_text,
        "retrieved_chunk_count": len(matches)
    }

def get_document_details(document_id: str, tenant_id: str) -> DocumentResponse:
    r = db.fetch_one(
        """
        SELECT d.id, d.tenant_id, d.ai_employee_id, d.source_type, d.source_url,
               d.file_key, d.title, d.content_hash, d.status, d.created_at,
               (SELECT COUNT(*) FROM document_chunks dc WHERE dc.document_id = d.id) AS chunk_count
        FROM documents d
        WHERE d.id = ? AND d.tenant_id = ?;
        """,
        (document_id, tenant_id)
    )
    if not r:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentResponse(
        id=r["id"],
        tenant_id=r["tenant_id"],
        ai_employee_id=r["ai_employee_id"],
        source_type=r["source_type"],
        source_url=r.get("source_url"),
        file_key=r.get("file_key"),
        title=r["title"],
        content_hash=r["content_hash"],
        status=r["status"],
        chunk_count=r["chunk_count"],
        created_at=str(r["created_at"]) if r.get("created_at") else None
    )
