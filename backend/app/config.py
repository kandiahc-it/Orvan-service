import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# Locate base directories
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()


class Settings:
    PROJECT_NAME: str = "ORVAN AI Customer Support Employee Platform"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # 1. Turso libSQL Database
    TURSO_DATABASE_URL: str = os.getenv("TURSO_DATABASE_URL", "file:orvan_dev.db")
    TURSO_AUTH_TOKEN: str = os.getenv("TURSO_AUTH_TOKEN", "")

    # 2. Google AI Studio
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # 3. Object Storage (Cloudflare R2 - Optional S3 Compatible)
    R2_ACCOUNT_ID: str = os.getenv("R2_ACCOUNT_ID", "")
    R2_ACCESS_KEY_ID: str = os.getenv("R2_ACCESS_KEY_ID", "")
    R2_SECRET_ACCESS_KEY: str = os.getenv("R2_SECRET_ACCESS_KEY", "")
    R2_BUCKET_NAME: str = os.getenv("R2_BUCKET_NAME", "orvan-knowledge-docs")

    # 3b. Supabase Storage & pgvector Vector Search (Recommended Serverless Cloud)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    SUPABASE_STORAGE_BUCKET: str = (
        os.getenv("SUPABASE_STORAGE_BUCKET")
        or os.getenv("SUPABASE_BUCKET")
        or "orvan-knowledge-docs"
    ).strip()

    # 4. Security & JWT
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", 
        "orvan-enterprise-jwt-secret-key-32chars-min-change-in-prod-xyz789"
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # 5. Server & CORS
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    CORS_ORIGINS_RAW: str = os.getenv(
        "CORS_ORIGINS", 
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000"
    )

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS_RAW.split(",") if origin.strip()]

    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    def is_local_database(self) -> bool:
        return (
            self.TURSO_DATABASE_URL.startswith("file:") 
            or self.TURSO_DATABASE_URL.endswith(".db")
            or "localhost" in self.TURSO_DATABASE_URL
        )

    @staticmethod
    def is_real_secret(value: str) -> bool:
        """Returns True if an env var contains a non-placeholder credential."""
        return bool(
            value
            and not value.startswith("dummy-")
            and not value.startswith("your-")
        )

    def is_supabase_configured(self) -> bool:
        """Returns True when Supabase URL and service_role/secret key are configured."""
        return (
            self.is_real_secret(self.SUPABASE_URL)
            and self.is_real_secret(self.SUPABASE_SERVICE_ROLE_KEY)
        )

    @staticmethod
    def build_supabase_headers(key: str, extra: dict = None) -> dict:
        """
        Builds headers compatible with both modern sb_secret_ keys (apikey only)
        and legacy service_role JWTs (apikey + Authorization: Bearer).
        """
        clean_key = (key or "").strip()
        headers = {"apikey": clean_key}
        if clean_key and not clean_key.startswith("sb_secret_"):
            headers["Authorization"] = f"Bearer {clean_key}"
        if extra:
            headers.update(extra)
        return headers


settings = Settings()
