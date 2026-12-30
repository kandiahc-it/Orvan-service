from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

# ------------------------------------------------------------------------------
# Auth & Token Schemas
# ------------------------------------------------------------------------------
class TokenPayload(BaseModel):
    sub: str
    tenant_id: str
    email: EmailStr
    role: str
    exp: int
    iat: int

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    tenant_id: str
    user_id: str
    email: str
    full_name: Optional[str] = ""
    role: str

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TenantRegisterRequest(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    full_name: Optional[str] = Field(default="", max_length=80)
    password: str = Field(..., min_length=8)
    plan_tier: str = Field(default="starter", pattern="^(starter|growth|business)$")

# ------------------------------------------------------------------------------
# User & Tenant Schemas
# ------------------------------------------------------------------------------
class UserResponse(BaseModel):
    id: str
    tenant_id: str
    email: EmailStr
    full_name: Optional[str] = ""
    role: str
    created_at: Optional[str] = None

class UserProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=80)

class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)

class TenantResponse(BaseModel):
    id: str
    business_name: str
    plan_tier: str
    status: str
    created_at: Optional[str] = None

class TenantUpdateRequest(BaseModel):
    business_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    plan_tier: Optional[str] = Field(default=None, pattern="^(starter|growth|business)$")

# ------------------------------------------------------------------------------
# AI Employee Configuration Schemas
# ------------------------------------------------------------------------------
class AIEmployeeBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=60)
    role_title: str = Field(default="Support Specialist", max_length=60)
    avatar_url: Optional[str] = None
    greeting_message: Optional[str] = "Hi! How can I help you today?"
    personality_style: str = Field(default="professional") # friendly, professional, premium, technical
    tone_balance: float = Field(default=0.5, ge=0.0, le=1.0) # 0.0 casual -> 1.0 formal
    response_depth: str = Field(default="concise") # concise, detailed
    empathy_level: float = Field(default=0.8, ge=0.0, le=1.0)
    emoji_policy: str = Field(default="occasional") # never, occasional, frequent
    brand_voice_prompt: Optional[str] = None
    widget_color_hex: str = Field(default="#4F46E5", pattern="^#[0-9a-fA-F]{6}$")
    is_active: bool = True

class AIEmployeeCreate(AIEmployeeBase):
    pass

class AIEmployeeUpdate(BaseModel):
    name: Optional[str] = None
    role_title: Optional[str] = None
    avatar_url: Optional[str] = None
    greeting_message: Optional[str] = None
    personality_style: Optional[str] = None
    tone_balance: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    response_depth: Optional[str] = None
    empathy_level: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    emoji_policy: Optional[str] = None
    brand_voice_prompt: Optional[str] = None
    widget_color_hex: Optional[str] = Field(default=None, pattern="^#[0-9a-fA-F]{6}$")
    is_active: Optional[bool] = None

class AIEmployeeResponse(AIEmployeeBase):
    id: str
    tenant_id: str
    created_at: Optional[str] = None

# ------------------------------------------------------------------------------
# Health & Status Schemas
# ------------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    environment: str
    database_connected: bool
    version: str
