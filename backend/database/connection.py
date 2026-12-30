import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import libsql_client
from app.config import settings

class DatabaseClient:
    """
    Unified database client supporting both Turso libSQL (remote serverless)
    and local libSQL/SQLite with strict foreign keys and tenant isolation.
    """

    def __init__(self, db_url: Optional[str] = None, auth_token: Optional[str] = None):
        self.db_url = db_url or settings.TURSO_DATABASE_URL
        self.auth_token = auth_token or settings.TURSO_AUTH_TOKEN
        self._is_remote = self.db_url.startswith(("libsql://", "https://", "wss://"))
        self._local_conn: Optional[sqlite3.Connection] = None
        self._libsql_client: Optional[Any] = None

    def _get_local_file_path(self) -> str:
        url = self.db_url
        if url.startswith("file:"):
            url = url[5:]
        # If relative, anchor to backend directory
        path = Path(url)
        if not path.is_absolute():
            backend_dir = Path(__file__).resolve().parent.parent
            path = backend_dir / url
        path.parent.mkdir(parents=True, exist_ok=True)
        return str(path)

    def get_connection(self):
        if not self._is_remote:
            file_path = self._get_local_file_path()
            conn = sqlite3.connect(file_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn
        else:
            # Normalize libsql:// to https:// because Turso cloud Hrana over WebSocket (wss://)
            # fails with 400 Bad Request on newer cloud regions, whereas HTTPS Hrana works reliably.
            url = self.db_url
            if url.startswith("libsql://"):
                url = url.replace("libsql://", "https://", 1)
            elif url.startswith("wss://"):
                url = url.replace("wss://", "https://", 1)

            return libsql_client.create_client_sync(
                url=url,
                auth_token=self.auth_token or None
            )

    def _remote_execute(self, query: str, params: Union[List, Tuple, Dict]) -> Any:
        """Executes a remote Turso query with one automatic retry on transient connection drops."""
        for attempt in range(2):
            client = self.get_connection()
            try:
                return client.execute(query, params)
            except Exception as exc:
                err_name = type(exc).__name__
                # Retry only on transient network/socket resets, never SQL errors
                if attempt == 0 and any(k in err_name for k in ("ServerDisconnected", "ClientConnection", "Timeout", "Disconnected")):
                    continue
                raise
            finally:
                try:
                    client.close()
                except Exception:
                    pass

    def execute(self, query: str, params: Optional[Union[List, Tuple, Dict]] = None) -> Any:
        params = params or ()
        if not self._is_remote:
            conn = self.get_connection()
            try:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute(query, params)
                    return cursor
            finally:
                conn.close()
        else:
            return self._remote_execute(query, params)

    def fetch_all(self, query: str, params: Optional[Union[List, Tuple, Dict]] = None) -> List[Dict[str, Any]]:
        params = params or ()
        if not self._is_remote:
            conn = self.get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(query, params)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
            finally:
                conn.close()
        else:
            res = self._remote_execute(query, params)
            columns = res.columns
            return [dict(zip(columns, row)) for row in res.rows]

    def fetch_one(self, query: str, params: Optional[Union[List, Tuple, Dict]] = None) -> Optional[Dict[str, Any]]:
        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def execute_script(self, script_text: str) -> None:
        """Execute multi-statement SQL script (DDL / migrations)."""
        if not self._is_remote:
            conn = self.get_connection()
            try:
                with conn:
                    conn.executescript(script_text)
            finally:
                conn.close()
        else:
            client = self.get_connection()
            try:
                import re
                clean_sql = re.sub(r"--.*$", "", script_text, flags=re.MULTILINE)
                statements = [s.strip() for s in clean_sql.split(";") if s.strip()]
                for stmt in statements:
                    client.execute(stmt)
            finally:
                client.close()

    def ping(self) -> bool:
        """Verify database connectivity."""
        try:
            res = self.fetch_one("SELECT 1 AS alive;")
            return bool(res and (res.get("alive") == 1 or list(res.values())[0] == 1))
        except Exception as e:
            print(f"[Database Ping Error]: {e}")
            return False


# Singleton instance for dependency injection
db = DatabaseClient()
