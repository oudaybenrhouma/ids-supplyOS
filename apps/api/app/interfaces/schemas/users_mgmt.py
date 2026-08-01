"""
User management request/response schemas.

Note: UserPublicSchema already lives in schemas/auth.py and is the
canonical safe representation. This module adds management-specific
request schemas (create, update, deactivate) and an IDS-internal
extended schema that includes `notes`.

Security rules:
  - hashed_password, mfa_secret never appear in any response
  - `notes` field on User is IDS-internal; exposed only via UserInternalSchema
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.interfaces.schemas.auth import UserPublicSchema


# ------------------------------------------------------------------ #
# Create user request
# ------------------------------------------------------------------ #

class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., description="UserRole enum value")
    organization_id: uuid.UUID
    job_title: str | None = Field(None, max_length=150)
    phone: str | None = Field(None, max_length=30)
    site_id: uuid.UUID | None = None
    preferred_language: str = Field("fr", max_length=5)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        errors = []
        if not any(c.isupper() for c in v):
            errors.append("at least one uppercase letter required")
        if not any(c.isdigit() for c in v):
            errors.append("at least one digit required")
        if errors:
            raise ValueError("; ".join(errors))
        return v


# ------------------------------------------------------------------ #
# Update user request
# ------------------------------------------------------------------ #

class UpdateUserRequest(BaseModel):
    """All fields optional — send only what you want to change."""

    first_name: str | None = Field(None, min_length=1, max_length=100)
    last_name: str | None = Field(None, min_length=1, max_length=100)
    job_title: str | None = Field(None, max_length=150)
    phone: str | None = Field(None, max_length=30)
    site_id: uuid.UUID | None = None
    preferred_language: str | None = Field(None, max_length=5)
    role: str | None = Field(None, description="Change role — permission-gated")
    avatar_url: str | None = None

    def to_update_dict(self) -> dict:
        """Return only explicitly set (non-None) fields."""
        return {k: v for k, v in self.model_dump().items() if v is not None}


# ------------------------------------------------------------------ #
# Response schemas
# ------------------------------------------------------------------ #

class UserInternalSchema(UserPublicSchema):
    """
    Extended user schema for IDS internal users.
    Adds: notes field (internal commentary).
    Still never returns hashed_password or mfa_secret.
    """

    notes: str | None = None  # 🔴 IDS internal only


class UserListSchema(BaseModel):
    """Paginated user list item — minimal fields for table display."""

    id: uuid.UUID
    email: str
    first_name: str
    last_name: str
    full_name: str = ""
    role: str
    organization_id: uuid.UUID
    site_id: uuid.UUID | None = None
    job_title: str | None = None
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @model_validator(mode="after")
    def compute_full_name(self) -> "UserListSchema":
        self.full_name = f"{self.first_name} {self.last_name}".strip()
        return self
