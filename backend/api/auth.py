import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from app.config import settings
from core.auth import get_current_user
from core.security import create_access_token, hash_password, verify_password
from database.connection import db
from models.schemas import (
    PasswordChangeRequest,
    TenantRegisterRequest,
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdate,
    UserResponse
)

router = APIRouter(prefix="/auth", tags=["Authentication & Multi-Tenant Onboarding"])

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_tenant(payload: TenantRegisterRequest):
    """
    Onboard a new organization / tenant:
    1. Creates tenant record with plan tier.
    2. Creates primary owner user with salted bcrypt password.
    3. Auto-provisions the default AI Employee profile.
    4. Logs audit event.
    5. Returns initial JWT session token scoped to the new tenant.
    """
    # Check if user email already exists
    existing_user = db.fetch_one("SELECT id FROM users WHERE email = ?;", (payload.email.lower(),))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists."
        )

    tenant_id = f"ten_{uuid.uuid4().hex[:12]}"
    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    ai_emp_id = f"emp_{uuid.uuid4().hex[:12]}"
    audit_id = f"aud_{uuid.uuid4().hex[:12]}"

    password_hash = hash_password(payload.password)

    # Insert Tenant
    db.execute(
        """
        INSERT INTO tenants (id, business_name, plan_tier, status)
        VALUES (?, ?, ?, 'active');
        """,
        (tenant_id, payload.business_name, payload.plan_tier)
    )

    # Insert Primary Admin User
    full_name = (payload.full_name or "").strip()
    db.execute(
        """
        INSERT INTO users (id, tenant_id, email, full_name, password_hash, role)
        VALUES (?, ?, ?, ?, ?, 'owner');
        """,
        (user_id, tenant_id, payload.email.lower(), full_name, password_hash)
    )

    # Provision Default AI Employee Profile
    db.execute(
        """
        INSERT INTO ai_employees (
            id, tenant_id, name, role_title, avatar_url, greeting_message,
            personality_style, tone_balance, response_depth, empathy_level,
            emoji_policy, brand_voice_prompt, widget_color_hex, is_active
        ) VALUES (
            ?, ?, ?, 'Support Specialist', NULL,
            'Hello! How can I assist you with your order or questions today?',
            'professional', 0.5, 'concise', 0.8,
            'occasional', 'Helpful, courteous, and strictly grounded in official policy.',
            '#4F46E5', 1
        );
        """,
        (ai_emp_id, tenant_id, f"{payload.business_name} AI Assistant")
    )

    # Record Audit Log
    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'create', 'tenant_onboarding', ?);
        """,
        (audit_id, tenant_id, user_id, f'{{"business_name": "{payload.business_name}", "plan": "{payload.plan_tier}"}}')
    )

    # Generate JWT access token
    token = create_access_token({
        "sub": user_id,
        "tenant_id": tenant_id,
        "email": payload.email.lower(),
        "role": "owner"
    })

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        tenant_id=tenant_id,
        user_id=user_id,
        email=payload.email.lower(),
        full_name=full_name,
        role="owner"
    )

@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest):
    """
    Authenticate tenant user with email and password,
    generating a scoped JWT bearer token.
    """
    user = db.fetch_one(
        """
        SELECT u.id, u.tenant_id, u.email, u.full_name, u.password_hash, u.role, t.status AS tenant_status
        FROM users u
        JOIN tenants t ON u.tenant_id = t.id
        WHERE u.email = ?;
        """,
        (payload.email.lower(),)
    )

    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if user["tenant_status"] != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your organization account is inactive or suspended."
        )

    token = create_access_token({
        "sub": user["id"],
        "tenant_id": user["tenant_id"],
        "email": user["email"],
        "role": user["role"]
    })

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        tenant_id=user["tenant_id"],
        user_id=user["id"],
        email=user["email"],
        full_name=user.get("full_name") or "",
        role=user["role"]
    )

@router.get("/me", response_model=UserResponse)
def get_current_user_profile(user: dict = Depends(get_current_user)):
    """Retrieve profile of currently authenticated user."""
    return UserResponse(
        id=user["id"],
        tenant_id=user["tenant_id"],
        email=user["email"],
        full_name=user.get("full_name") or "",
        role=user["role"],
        created_at=user.get("created_at")
    )

@router.put("/me", response_model=UserResponse)
def update_current_user_profile(
    payload: UserProfileUpdate,
    user: dict = Depends(get_current_user)
):
    """Update the authenticated user's display name."""
    clean_name = payload.full_name.strip()
    if not clean_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Full name cannot be empty.")

    db.execute(
        "UPDATE users SET full_name = ? WHERE id = ? AND tenant_id = ?;",
        (clean_name, user["id"], user["tenant_id"])
    )
    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'update', 'user_profile', ?);
        """,
        (f"aud_{uuid.uuid4().hex[:12]}", user["tenant_id"], user["id"], '{"updated": ["full_name"]}')
    )

    return UserResponse(
        id=user["id"],
        tenant_id=user["tenant_id"],
        email=user["email"],
        full_name=clean_name,
        role=user["role"],
        created_at=user.get("created_at")
    )

@router.put("/password")
def change_password(
    payload: PasswordChangeRequest,
    user: dict = Depends(get_current_user)
):
    """Update password for the currently authenticated user after verifying current password."""
    row = db.fetch_one(
        "SELECT password_hash FROM users WHERE id = ? AND tenant_id = ?;",
        (user["id"], user["tenant_id"])
    )
    if not row or not verify_password(payload.current_password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    new_hash = hash_password(payload.new_password)
    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ? AND tenant_id = ?;",
        (new_hash, user["id"], user["tenant_id"])
    )
    db.execute(
        """
        INSERT INTO audit_logs (id, tenant_id, actor_id, action_type, resource_type, metadata_json)
        VALUES (?, ?, ?, 'update', 'user_password', '{"changed": true}');
        """,
        (f"aud_{uuid.uuid4().hex[:12]}", user["tenant_id"], user["id"])
    )

    return {"status": "success", "message": "Password updated successfully."}
