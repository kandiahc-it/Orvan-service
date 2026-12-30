import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

# Ensure backend root is on Python path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from api.ai_employee import router as ai_employee_router
from api.auth import router as auth_router
from api.chat import router as chat_router
from api.documents import router as documents_router
from api.health import router as health_router
from api.knowledge import router as knowledge_router
from api.tenants import router as tenants_router
from app.config import settings
from database.connection import db
from database.migrate import run_migrations
from middleware.tenant import TenantContextMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application startup and shutdown lifecycle management:
    - Verifies Turso libSQL connection
    - Executes schema migrations
    """
    print("\n" + "="*70)
    print(" [ORVAN AI] Customer Support Employee Platform - Booting...")
    print(f" [Config] Environment: {settings.ENVIRONMENT}")
    print(f" [Config] Database URL: {settings.TURSO_DATABASE_URL}")
    print("="*70)

    try:
        # Run / verify database tables
        run_migrations()
        print(" [ORVAN AI] Database migration verified and ready.")
    except Exception as e:
        print(f" [ORVAN AI] [WARN] Migration startup warning: {e}")

    yield

    print(" [ORVAN AI] Application shutting down cleanly.")


app = FastAPI(
    title="ORVAN AI Customer Support Employee Platform",
    description="Multi-tenant, zero-hallucination autonomous AI customer support digital worker API.",
    version=settings.VERSION,
    lifespan=lifespan
)

LOCALHOST_ORIGIN_RE = re.compile(r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$")
PUBLIC_WIDGET_CORS_PATHS = ("/api/v1/chat/config", "/api/v1/chat/message")


class PublicWidgetCORSMiddleware:
    """Allows third-party websites embedding widget.js to call public chat endpoints."""

    def __init__(self, app):
        self.app = app

    @staticmethod
    def _is_dashboard_origin(origin: str) -> bool:
        clean = origin.rstrip("/")
        return clean in settings.cors_origins or bool(LOCALHOST_ORIGIN_RE.match(clean))

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        headers = dict(scope.get("headers") or [])
        origin_bytes = headers.get(b"origin")
        origin = origin_bytes.decode("latin-1") if origin_bytes else ""

        if origin and path in PUBLIC_WIDGET_CORS_PATHS and not self._is_dashboard_origin(origin):
            if scope.get("method") == "OPTIONS":
                resp = Response(
                    status_code=200,
                    headers={
                        "Access-Control-Allow-Origin": "*",
                        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                        "Access-Control-Allow-Headers": "Content-Type, X-Tenant-ID, Authorization, X-Request-ID",
                        "Access-Control-Max-Age": "86400",
                    },
                )
                await resp(scope, receive, send)
                return

            async def send_with_cors(message):
                if message["type"] == "http.response.start":
                    raw_headers = [
                        (k, v)
                        for k, v in (message.get("headers") or [])
                        if k.lower() != b"access-control-allow-origin"
                    ]
                    raw_headers.append((b"access-control-allow-origin", b"*"))
                    raw_headers.append(
                        (b"access-control-expose-headers", b"X-Request-ID, X-Response-Time-MS, X-Tenant-ID")
                    )
                    message["headers"] = raw_headers
                await send(message)

            await self.app(scope, receive, send_with_cors)
            return

        await self.app(scope, receive, send)


# 1. Tenant Context & Isolation Middleware (Inner)
app.add_middleware(TenantContextMiddleware)

# 2. CORS Configuration (Handles dashboard origins + localhost)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Response-Time-MS", "X-Tenant-ID"]
)

# 3. Public Embed Widget CORS (Outermost - enables third-party site widget embeds without opening private routes)
app.add_middleware(PublicWidgetCORSMiddleware)

# 3. Mount Routers
API_V1_PREFIX = "/api/v1"
app.include_router(health_router, prefix=API_V1_PREFIX)
app.include_router(auth_router, prefix=API_V1_PREFIX)
app.include_router(tenants_router, prefix=API_V1_PREFIX)
app.include_router(ai_employee_router, prefix=API_V1_PREFIX)
app.include_router(documents_router, prefix=API_V1_PREFIX)
app.include_router(chat_router, prefix=API_V1_PREFIX)
app.include_router(knowledge_router, prefix=API_V1_PREFIX)

@app.get("/")
def root():
    return {
        "platform": "ORVAN AI Customer Support Employee Platform",
        "status": "operational",
        "version": settings.VERSION,
        "docs": "/docs",
        "health": "/api/v1/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
