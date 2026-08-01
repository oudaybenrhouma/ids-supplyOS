"""
Auth API request/response schemas.

Security rules enforced here:
  - hashed_password, mfa_secret never appear in any response schema
  - full_name is computed as a plain field, not a @property (Pydantic v2 compat)
  - cost/margin fields are never in user schemas
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


# ------------------------------------------------------------------ #
# Request schemas
# ------------------------------------------------------------------ #

class LoginRequest(BaseModel):
    """Credentials for password-based login."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class RefreshRequest(BaseModel):
    """
    Used when refresh token is sent in request body (non-cookie API clients).
    Browser clients use the ids_refresh httpOnly cookie instead.
    """

    refresh_token: str | None = None


class RegisterRequest(BaseModel):
    """Create a new user account. IDS_ADMIN only."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: str
    organization_id: uuid.UUID
    job_title: str | None = None
    phone: str | None = None
    site_id: uuid.UUID | None = None

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        errors = []
        if not any(c.isupper() for c in v):
            errors.append("at least one uppercase letter required")
        if not any(c.isdigit() for c in v):
            errors.append("at least one digit required")
        if errors:
            raise ValueError("; ".join(errors))
        return v


class ChangePasswordRequest(BaseModel):
    """Change current user's own password."""

    current_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        errors = []
        if not any(c.isupper() for c in v):
            errors.append("at least one uppercase letter required")
        if not any(c.isdigit() for c in v):
            errors.append("at least one digit required")
        if errors:
            raise ValueError("; ".join(errors))
        return v

    @model_validator(mode="after")
    def passwords_differ(self) -> "ChangePasswordRequest":
        if self.current_password == self.new_password:
            raise ValueError("New password must differ from current password")
        return self


# ------------------------------------------------------------------ #
# Response schemas
# ------------------------------------------------------------------ #

class TokenResponse(BaseModel):
    """
    Returned on successful login or token refresh.
    The access_token is also set as an httpOnly cookie (ids_access).
    The refresh_token is set as an httpOnly cookie (ids_refresh) only.
    """

    token_type: str = "bearer"
    access_token: str
    expires_in: int  # seconds until access token expiry


class UserPublicSchema(BaseModel):
    """
    Safe user representation — never includes:
      hashed_password, mfa_secret, refresh_token_hash, notes (internal)
      cost_price, margin (not on user, but documented for clarity)

    full_name is computed at serialization time via model_validator,
    not as a @property (Pydantic v2 does not call @property on models).
    """

    id: uuid.UUID
    email: str
    first_name: str
    last_name: str
    full_name: str = ""          # populated by model_validator below
    role: str
    organization_id: uuid.UUID
    site_id: uuid.UUID | None = None
    job_title: str | None = None
    phone: str | None = None
    is_active: bool
    is_email_verified: bool
    preferred_language: str
    avatar_url: str | None = None
    last_login_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @model_validator(mode="after")
    def compute_full_name(self) -> "UserPublicSchema":
        self.full_name = f"{self.first_name} {self.last_name}".strip()
        return self


class MeResponse(BaseModel):
    """Response for GET /api/v1/auth/me."""

    user: UserPublicSchema
    permissions: list[str]
