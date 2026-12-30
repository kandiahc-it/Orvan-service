import time
import uuid
from typing import Callable, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import jwt

from app.config import settings
from core.security import decode_access_token

class TenantContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware that establishes tenant context on every inbound request,
    inspects security claims, and ensures strict multi-tenant boundary isolation.
    """

    PUBLIC_PREFIXES = (
        "/api/v1/health",
        "/api/v1/auth",
        "/api/v1/widget",
        "/api/v1/chat",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/static",
        "/favicon.ico"
    )

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Preflight CORS requests must pass straight through without authentication
        if request.method == "OPTIONS":
            return await call_next(request)

        start_time = time.time()
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        
        # Attach request metadata
        request.state.request_id = request_id
        request.state.tenant_id = None
        request.state.user_id = None

        path = request.url.path

        # Extract authorization token if present
        auth_header = request.headers.get("Authorization")
        tenant_header = request.headers.get("X-Tenant-ID")

        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            try:
                payload = decode_access_token(token)
                token_tenant_id = payload.get("tenant_id")
                token_user_id = payload.get("sub")

                # If both header and token tenant exist, verify match
                if tenant_header and tenant_header != token_tenant_id:
                    return JSONResponse(
                        status_code=403,
                        content={
                            "detail": "Cross-tenant violation: X-Tenant-ID does not match token tenant_id."
                        }
                    )

                request.state.tenant_id = token_tenant_id
                request.state.user_id = token_user_id
            except jwt.PyJWTError:
                # Token decode failure; if path is protected, dependency or check will block
                pass
        elif tenant_header:
            request.state.tenant_id = tenant_header

        # Guard: If route is private and tenant_id could not be resolved, reject early
        is_public = any(path.startswith(prefix) for prefix in self.PUBLIC_PREFIXES) or path == "/"
        if not is_public and not request.state.tenant_id:
            # Check if it is an API route requiring authentication
            if path.startswith("/api/v1/"):
                return JSONResponse(
                    status_code=401,
                    content={
                        "detail": "Unscoped request: Protected endpoint requires valid tenant authentication."
                    },
                    headers={"WWW-Authenticate": "Bearer"}
                )

        response = await call_next(request)

        # Inject tracing and tenant headers into response
        duration_ms = round((time.time() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-MS"] = str(duration_ms)
        if request.state.tenant_id:
            response.headers["X-Tenant-ID"] = str(request.state.tenant_id)

        return response
