from typing import Any, Callable, Dict, List, Optional
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.config import settings
from core.errors import TenantIsolationException, UnauthorizedException
from core.security import decode_access_token
from database.connection import db

security_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme)
) -> Dict[str, Any]:
    """
    FastAPI dependency that extracts and validates the Bearer JWT token,
    retrieving the authenticated user record and verifying tenant membership.
    """
    if not credentials or not credentials.credentials:
        raise UnauthorizedException("Authorization bearer token is missing.")

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise UnauthorizedException("Access token has expired. Please re-authenticate.")
    except (jwt.PyJWTError, Exception) as e:
        raise UnauthorizedException(f"Invalid access token: {str(e)}")

    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")

    if not user_id or not tenant_id:
        raise UnauthorizedException("Malformed token: missing user or tenant claim.")

    # Strictly check user exists in database within this tenant
    user = db.fetch_one(
        "SELECT id, tenant_id, email, full_name, role, created_at FROM users WHERE id = ? AND tenant_id = ?;",
        (user_id, tenant_id)
    )

    if not user:
        raise UnauthorizedException("User account not found or has been revoked.")

    # Verify tenant status is active
    tenant = db.fetch_one(
        "SELECT id, status, plan_tier FROM tenants WHERE id = ?;",
        (tenant_id,)
    )

    if not tenant or tenant.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant account is suspended or inactive."
        )

    return {
        "id": user["id"],
        "tenant_id": user["tenant_id"],
        "email": user["email"],
        "full_name": user.get("full_name") or "",
        "role": user["role"],
        "created_at": str(user["created_at"]) if user.get("created_at") else None,
        "plan_tier": tenant.get("plan_tier", "starter")
    }


def get_current_tenant_id(
    current_user: Dict[str, Any] = Depends(get_current_user),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID")
) -> str:
    """
    FastAPI dependency ensuring tenant isolation:
    Injects the verified tenant_id from the authenticated user token.
    If an explicit X-Tenant-ID header is provided, verifies that it matches
    the user's token tenant to prevent cross-tenant data leakage.
    """
    token_tenant_id = current_user.get("tenant_id")

    if x_tenant_id and x_tenant_id != token_tenant_id:
        raise TenantIsolationException(
            f"Tenant mismatch: provided X-Tenant-ID '{x_tenant_id}' does not match authenticated tenant '{token_tenant_id}'."
        )

    return token_tenant_id


def require_roles(allowed_roles: List[str]) -> Callable:
    """
    Factory dependency enforcing Role-Based Access Control (RBAC).
    Example: Depends(require_roles(["owner", "admin"]))
    """
    def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = current_user.get("role", "")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Action requires one of the following roles: {allowed_roles}. Your role: '{user_role}'."
            )
        return current_user
    return role_checker
