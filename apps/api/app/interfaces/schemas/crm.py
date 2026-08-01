"""
CRM activity request/response schemas.

All CRM data is IDS-internal. Customer roles must never receive these
schemas — the router enforces this via Permission.CRM_READ.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ActivityType = Literal["call", "email", "visit", "demo", "follow_up", "note", "other"]


class CreateCRMActivityRequest(BaseModel):
    organization_id: uuid.UUID
    activity_type: ActivityType
    subject: str = Field(..., min_length=1, max_length=500)
    activity_date: datetime
    description: str | None = None
    outcome: str | None = None
    follow_up_date: datetime | None = None
    contact_user_id: uuid.UUID | None = None
    rfq_id: uuid.UUID | None = None
    quote_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None


class UpdateCRMActivityRequest(BaseModel):
    activity_type: ActivityType | None = None
    subject: str | None = Field(None, min_length=1, max_length=500)
    activity_date: datetime | None = None
    description: str | None = None
    outcome: str | None = None
    follow_up_date: datetime | None = None
    contact_user_id: uuid.UUID | None = None

    def to_update_dict(self) -> dict:
        return {k: v for k, v in self.model_dump().items() if v is not None}


class CompleteFollowUpRequest(BaseModel):
    outcome: str | None = None


class CRMActivitySchema(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    created_by: uuid.UUID
    activity_type: str
    subject: str
    description: str | None = None
    outcome: str | None = None
    activity_date: datetime
    follow_up_date: datetime | None = None
    contact_user_id: uuid.UUID | None = None
    rfq_id: uuid.UUID | None = None
    quote_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
