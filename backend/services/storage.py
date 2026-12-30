import hashlib
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import quote
import boto3
from botocore.config import Config
import httpx
from app.config import settings


class R2StorageService:
    """
    Unified Cloud Object Storage Service supporting:
    1. Supabase Storage (recommended free-tier cloud storage via HTTPS REST)
    2. Cloudflare R2 (optional S3-compatible bucket)
    3. Local filesystem fallback (`storage/r2_mock`) for offline dev & unit tests
    """

    def __init__(self):
        self.account_id = settings.R2_ACCOUNT_ID
        self.access_key = settings.R2_ACCESS_KEY_ID
        self.secret_key = settings.R2_SECRET_ACCESS_KEY
        self.bucket_name = settings.R2_BUCKET_NAME

        self.supabase_url = settings.SUPABASE_URL
        self.supabase_key = settings.SUPABASE_SERVICE_ROLE_KEY
        self.supabase_bucket = settings.SUPABASE_STORAGE_BUCKET
        self.use_supabase = settings.is_supabase_configured()

        self.use_r2 = bool(
            not self.use_supabase
            and settings.is_real_secret(self.account_id)
            and settings.is_real_secret(self.access_key)
            and settings.is_real_secret(self.secret_key)
        )
        self.is_configured = self.use_supabase or self.use_r2

        self.mock_dir = Path(__file__).resolve().parent.parent / "storage" / "r2_mock"
        if not self.is_configured:
            self.mock_dir.mkdir(parents=True, exist_ok=True)

        if self.use_r2:
            self.s3_client = boto3.client(
                "s3",
                endpoint_url=f"https://{self.account_id}.r2.cloudflarestorage.com",
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name="auto",
                config=Config(signature_version="s3v4")
            )
        else:
            self.s3_client = None

    @property
    def active_backend(self) -> str:
        """Returns the active storage backend identifier."""
        if self.use_supabase:
            return "supabase"
        if self.use_r2 and self.s3_client:
            return "r2"
        return "local"

    def _supabase_headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        return settings.build_supabase_headers(self.supabase_key, extra)

    def _supabase_object_url(self, object_key: str) -> str:
        encoded_key = quote(object_key.lstrip("/"), safe="/")
        return f"{self.supabase_url}/storage/v1/object/{self.supabase_bucket}/{encoded_key}"

    def _ensure_supabase_bucket(self) -> None:
        """Creates the private Supabase storage bucket if it does not yet exist."""
        url = f"{self.supabase_url}/storage/v1/bucket"
        payload = {
            "id": self.supabase_bucket,
            "name": self.supabase_bucket,
            "public": False,
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=payload, headers=self._supabase_headers())
            # 200/201 created, 409 already exists
            if resp.status_code not in (200, 201, 409):
                resp.raise_for_status()

    @staticmethod
    def compute_content_hash(content_bytes: bytes) -> str:
        """Computes SHA-256 hash for deduplication and integrity check."""
        return hashlib.sha256(content_bytes).hexdigest()

    def upload_file(
        self,
        file_bytes: bytes,
        tenant_id: str,
        ai_employee_id: str,
        filename: str,
        content_type: str = "application/octet-stream"
    ) -> Tuple[str, str]:
        """
        Uploads document under strict tenant-isolated key:
        `tenants/{tenant_id}/{ai_employee_id}/{content_hash[:16]}/{filename}`
        Returns (object_key, content_hash).
        """
        content_hash = self.compute_content_hash(file_bytes)
        safe_filename = filename.replace(" ", "_")
        object_key = f"tenants/{tenant_id}/{ai_employee_id}/{content_hash[:16]}/{safe_filename}"

        backend = self.active_backend
        if backend == "supabase":
            url = self._supabase_object_url(object_key)
            headers = self._supabase_headers({
                "Content-Type": content_type,
                "x-upsert": "true",
            })
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, content=file_bytes, headers=headers)
                if resp.status_code in (400, 404) and "bucket" in resp.text.lower():
                    self._ensure_supabase_bucket()
                    resp = client.post(url, content=file_bytes, headers=headers)
                resp.raise_for_status()
        elif backend == "r2":
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=object_key,
                Body=file_bytes,
                ContentType=content_type,
                Metadata={
                    "tenant_id": tenant_id,
                    "ai_employee_id": ai_employee_id,
                    "content_hash": content_hash
                }
            )
        else:
            local_path = self.mock_dir / object_key
            local_path.parent.mkdir(parents=True, exist_ok=True)
            with open(local_path, "wb") as f:
                f.write(file_bytes)

        return object_key, content_hash

    def get_file_bytes(self, object_key: str) -> bytes:
        """Retrieves raw object bytes from active storage backend."""
        backend = self.active_backend
        if backend == "supabase":
            url = self._supabase_object_url(object_key)
            with httpx.Client(timeout=30.0) as client:
                resp = client.get(url, headers=self._supabase_headers())
                if resp.status_code == 404:
                    raise FileNotFoundError(f"Storage object not found at key: {object_key}")
                resp.raise_for_status()
                return resp.content
        elif backend == "r2":
            resp = self.s3_client.get_object(Bucket=self.bucket_name, Key=object_key)
            return resp["Body"].read()
        else:
            local_path = self.mock_dir / object_key
            if not local_path.exists():
                raise FileNotFoundError(f"Storage object not found at key: {object_key}")
            with open(local_path, "rb") as f:
                return f.read()

    def generate_signed_url(self, object_key: str, expiration_seconds: int = 3600) -> str:
        """Generates time-limited signed URL for private object retrieval."""
        backend = self.active_backend
        if backend == "supabase":
            encoded_key = quote(object_key.lstrip("/"), safe="/")
            url = f"{self.supabase_url}/storage/v1/object/sign/{self.supabase_bucket}/{encoded_key}"
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(
                    url,
                    json={"expiresIn": expiration_seconds},
                    headers=self._supabase_headers({"Content-Type": "application/json"}),
                )
                resp.raise_for_status()
                signed_path = resp.json().get("signedURL", "")
                if signed_path.startswith("http"):
                    return signed_path
                return f"{self.supabase_url}/storage/v1{signed_path}"
        elif backend == "r2":
            return self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": object_key},
                ExpiresIn=expiration_seconds
            )
        else:
            return f"/api/v1/documents/raw-file?key={object_key}"

    def delete_file(self, object_key: str) -> None:
        """Deletes object from active storage backend."""
        backend = self.active_backend
        if backend == "supabase":
            url = f"{self.supabase_url}/storage/v1/object/{self.supabase_bucket}"
            with httpx.Client(timeout=20.0) as client:
                resp = client.request(
                    "DELETE",
                    url,
                    json={"prefixes": [object_key]},
                    headers=self._supabase_headers({"Content-Type": "application/json"}),
                )
                if resp.status_code not in (200, 204, 404):
                    resp.raise_for_status()
        elif backend == "r2":
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=object_key)
        else:
            local_path = self.mock_dir / object_key
            if local_path.exists():
                local_path.unlink()


storage_service = R2StorageService()
