import os
import sys
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.config import settings
from database.connection import db
from services.storage import storage_service
from services.vector_store import vector_store

REQUIRED_VARS = [
    ("TURSO_DATABASE_URL", settings.TURSO_DATABASE_URL),
    ("JWT_SECRET_KEY", settings.JWT_SECRET_KEY),
    ("GEMINI_API_KEY", settings.GEMINI_API_KEY),
]

OPTIONAL_VARS = [
    ("TURSO_AUTH_TOKEN", settings.TURSO_AUTH_TOKEN),
    ("SUPABASE_URL", settings.SUPABASE_URL),
    ("SUPABASE_SERVICE_ROLE_KEY", settings.SUPABASE_SERVICE_ROLE_KEY),
    ("SUPABASE_STORAGE_BUCKET", settings.SUPABASE_STORAGE_BUCKET),
    ("R2_ACCOUNT_ID", settings.R2_ACCOUNT_ID),
    ("R2_ACCESS_KEY_ID", settings.R2_ACCESS_KEY_ID),
    ("R2_SECRET_ACCESS_KEY", settings.R2_SECRET_ACCESS_KEY)
]

def validate_environment():
    print("\n" + "="*75)
    print("  ORVAN AI Platform - Environment & Connection Diagnostics")
    print("="*75)

    all_passed = True

    # 1. Check Required Environment Variables
    print("\n[1] Environment Variables:")
    for var_name, var_val in REQUIRED_VARS:
        if var_val and not var_val.startswith("your-"):
            masked = var_val[:6] + "..." if len(var_val) > 8 else "***"
            print(f"    [PASS] {var_name:<24} = {masked}")
        else:
            print(f"    [WARN] {var_name:<24} is missing or placeholder value.")
            if var_name in ("TURSO_DATABASE_URL", "JWT_SECRET_KEY"):
                all_passed = False

    for var_name, var_val in OPTIONAL_VARS:
        status = "[SET]" if settings.is_real_secret(var_val) else "[EMPTY/OPTIONAL]"
        print(f"    {status} {var_name:<24}")

    print("\n[1b] Active Cloud Backends:")
    print(f"    - Object Storage Backend : {storage_service.active_backend}")
    print(f"    - Vector Search Backend  : {vector_store.active_backend}")

    # 2. Database Connectivity Check
    print("\n[2] Turso / libSQL Connectivity:")
    db_alive = db.ping()
    if db_alive:
        print(f"    [PASS] Database ping successful ({settings.TURSO_DATABASE_URL})")
    else:
        print(f"    [FAIL] Cannot ping database at ({settings.TURSO_DATABASE_URL})")
        all_passed = False

    # 3. Schema & Foreign Keys Check
    print("\n[3] Schema Integrity Check:")
    try:
        tables = db.fetch_all("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        table_names = [t["name"] for t in tables]
        expected = [
            "tenants", "users", "ai_employees", "documents", "document_chunks",
            "integrations", "permissions", "business_rules", "conversations",
            "messages", "actions", "knowledge_feedback", "audit_logs"
        ]
        missing = [t for t in expected if t not in table_names]
        
        if not missing:
            print(f"    [PASS] All {len(expected)} relational tables verified present.")
        else:
            print(f"    [FAIL] Missing tables: {missing}")
            all_passed = False

        fk_row = db.fetch_one("PRAGMA foreign_keys;")
        fk_enabled = list(fk_row.values())[0] if fk_row else 0
        if fk_enabled == 1:
            print("    [PASS] SQLite Foreign Key enforcement is active (ON DELETE CASCADE ready).")
        else:
            print("    [WARN] Foreign keys pragma is not active in this session.")
    except Exception as e:
        print(f"    [FAIL] Schema check error: {e}")
        all_passed = False

    print("\n" + "="*75)
    if all_passed:
        print("  [DIAGNOSTIC STATUS]: ALL CHECKS PASSED - Ready for Production / Dev")
    else:
        print("  [DIAGNOSTIC STATUS]: COMPLETED WITH WARNINGS (Check output above)")
    print("="*75 + "\n")
    return all_passed

if __name__ == "__main__":
    success = validate_environment()
    sys.exit(0 if success else 1)
