"""
Organisation and Site request/response schemas.

Security rules:
  - OrganizationPublicSchema: safe for any authenticated user (no internal notes)
  - OrganizationInternalSchema: includes `notes` — IDS internal only
  - Site schemas: no internal notes leaked to non-IDS callers
    (the router controls which schema is used per role)
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from slugify import slugify as _slugify


# ------------------------------------------------------------------ #
# Organisation request schemas
# ------------------------------------------------------------------ #

class CreateOrganizationRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    tax_id: str | None = Field(None, max_length=50)
    industry: str | None = Field(None, max_length=100)
    country: str = Field("TN", min_length=2, max_length=3)
    city: str | None = Field(None, max_length=100)
    address: str | None = None
    postal_code: str | None = Field(None, max_length=20)
    phone: str | None = Field(None, max_length=30)
    website: str | None = Field(None, max_length=255)
    notes: str | None = None  # 🔴 IDS internal only

    @model_validator(mode="after")
    def auto_slug(self) -> "CreateOrganizationRequest":
        """Slug is always derived from name — not provided by the caller."""
        self._slug = _slugify(self.name)[:120]
        return self

    @property
    def slug(self) -> str:
        return getattr(self, "_slug", _slugify(self.name)[:120])


class UpdateOrganizationRequest(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=255)
    tax_id: str | None = Field(None, max_length=50)
    industry: str | None = Field(None, max_length=100)
    country: str | None = Field(None, min_length=2, max_length=3)
    city: str | None = Field(None, max_length=100)
    address: str | None = None
    postal_code: str | None = Field(None, max_length=20)
    phone: str | None = Field(None, max_length=30)
    website: str | None = Field(None, max_length=255)
    notes: str | None = None  # 🔴 IDS internal only

    def to_update_dict(self) -> dict:
        """Return only explicitly set (non-None) fields."""
        return {k: v for k, v in self.model_dump().items() if v is not None}


# ------------------------------------------------------------------ #
# Organisation response schemas
# ------------------------------------------------------------------ #

class OrganizationPublicSchema(BaseModel):
    """Returned to all authenticated users (including customers viewing their own org)."""

    id: uuid.UUID
    name: str
    slug: str
    tax_id: str | None = None
    industry: str | None = None
    country: str
    city: str | None = None
    address: str | None = None
    postal_code: str | None = None
    phone: str | None = None
    website: str | None = None
    logo_url: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrganizationInternalSchema(OrganizationPublicSchema):
    """Returned to IDS internal users — adds the internal notes field."""

    notes: str | None = None  # 🔴 IDS internal only
    is_ids_tenant: bool


# ------------------------------------------------------------------ #
# Site request schemas
# ------------------------------------------------------------------ #

class CreateSiteRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    site_code: str | None = Field(None, max_length=50)
    address: str | None = None
    city: str | None = Field(None, max_length=100)
    postal_code: str | None = Field(None, max_length=20)
    contact_name: str | None = Field(None, max_length=200)
    contact_email: str | None = Field(None, max_length=254)
    contact_phone: str | None = Field(None, max_length=30)
    notes: str | None = None


class UpdateSiteRequest(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=255)
    site_code: str | None = Field(None, max_length=50)
    address: str | None = None
    city: str | None = Field(None, max_length=100)
    postal_code: str | None = Field(None, max_length=20)
    contact_name: str | None = Field(None, max_length=200)
    contact_email: str | None = Field(None, max_length=254)
    contact_phone: str | None = Field(None, max_length=30)
    notes: str | None = None

    def to_update_dict(self) -> dict:
        return {k: v for k, v in self.model_dump().items() if v is not None}


# ------------------------------------------------------------------ #
# Site response schemas
# ------------------------------------------------------------------ #

class SiteSchema(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    site_code: str | None = None
    address: str | None = None
    city: str | None = None
    postal_code: str | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
