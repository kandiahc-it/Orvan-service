import os
import shutil
import sys
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.config import settings
from database.connection import DatabaseClient, db
from database.migrate import run_migrations
from services.storage import storage_service
from services.vector_store import vector_store
from app.main import app

@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Create temporary isolated SQLite, local storage, and LanceDB directories for tests."""
    test_db_file = tempfile.NamedTemporaryFile(suffix="_test.db", delete=False)
    test_db_path = test_db_file.name
    test_db_file.close()
    temp_storage_dir = tempfile.mkdtemp(prefix="orvan_test_storage_")
    temp_vector_dir = tempfile.mkdtemp(prefix="orvan_test_vectors_")

    # Point db singleton to temporary database
    db.db_url = f"file:{test_db_path}"
    db._is_remote = False

    # Isolate storage & vector store singletons to temporary local directories during tests
    storage_service.use_supabase = False
    storage_service.use_r2 = False
    storage_service.is_configured = False
    storage_service.mock_dir = Path(temp_storage_dir)

    vector_store.use_supabase = False
    vector_store.db_path = Path(temp_vector_dir)
    vector_store._db = None
    vector_store._table = None

    # Run migrations
    run_migrations(db)

    yield db

    # Cleanup
    for path_to_remove in (test_db_path,):
        try:
            os.remove(path_to_remove)
        except Exception:
            pass
    for dir_to_remove in (temp_storage_dir, temp_vector_dir):
        shutil.rmtree(dir_to_remove, ignore_errors=True)

@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)
