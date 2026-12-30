import sys
from pathlib import Path
from typing import List

# Ensure parent directory is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from database.connection import db, DatabaseClient

EXPECTED_TABLES = [
    "tenants",
    "users",
    "ai_employees",
    "documents",
    "document_chunks",
    "integrations",
    "permissions",
    "business_rules",
    "conversations",
    "messages",
    "actions",
    "knowledge_feedback",
    "audit_logs"
]

def run_migrations(client: DatabaseClient = None) -> List[str]:
    """
    Executes the DDL schema migration on the target libSQL / SQLite database.
    Returns list of successfully verified tables.
    """
    target_client = client or db
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found at: {schema_path}")

    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    print(f"[*] Connecting to database: {target_client.db_url}")
    print("[*] Applying schema DDL migration...")
    target_client.execute_script(schema_sql)

    # Idempotent column migrations for existing databases (e.g. live Turso)
    user_cols_rows = target_client.fetch_all("PRAGMA table_info(users);")
    user_col_names = {r["name"] for r in user_cols_rows}
    if "full_name" not in user_col_names:
        print("[*] Adding missing 'full_name' column to users table...")
        target_client.execute("ALTER TABLE users ADD COLUMN full_name TEXT DEFAULT '';")

    # Verification: check tables in sqlite_master
    rows = target_client.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
    )
    existing_tables = [row["name"] for row in rows]

    print(f"[+] Found {len(existing_tables)} tables in database:")
    for t in existing_tables:
        status = " [OK]" if t in EXPECTED_TABLES else ""
        print(f"    - {t}{status}")

    # Check for missing tables
    missing = [t for t in EXPECTED_TABLES if t not in existing_tables]
    if missing:
        raise RuntimeError(f"Migration incomplete! Missing required tables: {missing}")

    # Verify foreign keys are enabled
    fk_check = target_client.fetch_one("PRAGMA foreign_keys;")
    fk_val = list(fk_check.values())[0] if fk_check else 0
    print(f"[+] Foreign keys pragma: {'ENABLED' if fk_val == 1 else 'DISABLED'}")

    print("[SUCCESS] All 13 relational tables and indices migrated successfully.")
    return existing_tables

if __name__ == "__main__":
    try:
        run_migrations()
    except Exception as e:
        print(f"[FATAL] Migration failed: {e}", file=sys.stderr)
        sys.exit(1)
