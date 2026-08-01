"""
Notification request/response schemas.
All fields are user-safe — no cross-tenant data.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class NotificationSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    organization_id: uuid.UUID
    notification_type: str
    title: str
    body: str | None = None
    action_url: str | None = None
    entity_type: str | None = None
    entity_id: str | None = None
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime
    model_config = {"from_attributes": True}


class UnreadCountSchema(BaseModel):
    unread_count: int


class MarkReadResponse(BaseModel):
    id: uuid.UUID
    is_read: bool
    message: str = "Notification marked as read"


class MarkAllReadResponse(BaseModel):
    updated_count: int
    message: str = "All notifications marked as read"
