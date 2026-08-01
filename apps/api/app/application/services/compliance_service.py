"""
ComplianceService — core business logic for compliance tracking.

Responsibilities:
  - Customer asset CRUD
  - Compliance item CRUD with expiry-window queries
  - Compliance event append + completion
  - Document linking on compliance items
  - Expiry calculations (30/60/90 days windows, expired)
  - Audit-pack metadata generation (list all documents for an org/audit)
  - Audit logs on all mutations
  - Tenant isolation via verify_org_access()

Permission model:
  - COMPLIANCE_READ   → list/get assets, items, events, expiry dashboard
                        (all customer roles + IDS read roles)
  - COMPLIANCE_WRITE  → create/update assets, items, link documents, create events
                        (CUSTOMER_HSE, IDS_ENGINEER, IDS_MANAGER, IDS_ADMIN)
  - COMPLIANCE_MANAGE → archive/delete items, IDS cross-org queries
                        (IDS_ENGINEER, IDS_MANAGER, IDS_ADMIN)

Architecture:
  - No FastAPI imports
  - Expiry window calculations are deterministic Python — no AI involved
  - All DB access through repositories
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any

import structlog

from app.core.dependencies import CurrentUser, verify_org_access
from app.core.errors import BusinessRuleError, NotFoundError, PermissionDeniedError
from app.core.permissions import Permission
from app.domain.enums import DocumentStatus
from app.infrastructure.database.models.compliance import (
    ComplianceEvent,
    ComplianceItem,
    CustomerAsset,
)
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.compliance_repository import (
    ComplianceEventRepository,
    ComplianceItemRepository,
    CustomerAssetRepository,
)

log = structlog.get_logger(__name__)

# Expiry window thresholds
EXPIRY_WINDOWS = (30, 60, 90)


# ------------------------------------------------------------------ #
# Event type constants
# ------------------------------------------------------------------ #

class ComplianceEventType:
    ITEM_CREATED       = "compliance.item_created"
    ITEM_UPDATED       = "compliance.item_updated"
    ITEM_ARCHIVED      = "compliance.item_archived"
    STATUS_CHANGED     = "compliance.status_changed"
    DOCUMENT_ATTACHED  = "compliance.document_attached"
    REVIEWED           = "compliance.reviewed"
    RENEWAL_SUBMITTED  = "compliance.renewal_submitted"
    REMINDER_SENT      = "compliance.reminder_sent"
    COMPLETED          = "compliance.completed"
    OVERRIDDEN         = "compliance.overridden"
    REMINDER_CREATED   = "compliance.reminder_created"


# ------------------------------------------------------------------ #
# Input dataclasses
# ------------------------------------------------------------------ #

@dataclass
class CreateAssetInput:
    organization_id: uuid.UUID
    name: str
    asset_type: str
    site_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    asset_code: str | None = None
    description: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    location_detail: str | None = None
    commissioned_date: date | None = None
    notes: str | None = None


@dataclass
class UpdateAssetInput:
    name: str | None = None
    asset_type: str | None = None
    site_id: uuid.UUID | None = None
    asset_code: str | None = None
    description: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    location_detail: str | None = None
    commissioned_date: date | None = None
    decommissioned_date: date | None = None
    is_active: bool | None = None
    notes: str | None = None


@dataclass
class CreateComplianceItemInput:
    organization_id: uuid.UUID
    requirement_type: str
    title: str
    asset_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    category: str | None = None
    reference_number: str | None = None
    issuing_body: str | None = None
    standard: str | None = None
    description: str | None = None
    issued_date: date | None = None
    expiry_date: date | None = None
    renewal_frequency_days: int | None = None
    renewal_reminder_days: int = 30
    notes: str | None = None


@dataclass
class UpdateComplianceItemInput:
    title: str | None = None
    requirement_type: str | None = None
    category: str | None = None
    reference_number: str | None = None
    issuing_body: str | None = None
    standard: str | None = None
    description: str | None = None
    issued_date: date | None = None
    expiry_date: date | None = None
    renewal_frequency_days: int | None = None
    renewal_reminder_days: int | None = None
    status: str | None = None
    notes: str | None = None


@dataclass
class LinkDocumentInput:
    """Link an uploaded document to a compliance item."""
    document_file_key: str
    document_file_name: str
    document_mime_type: str | None = None
    document_file_size_bytes: int | None = None


@dataclass
class CreateEventInput:
    event_type: str
    description: str | None = None
    due_date: date | None = None
    metadata: dict | None = None


# ------------------------------------------------------------------ #
# Expiry summary dataclass
# ------------------------------------------------------------------ #

@dataclass
class ExpiryWindow:
    """Result of expiry window calculation."""
    window_days: int
    items: list[ComplianceItem]

    @property
    def count(self) -> int:
        return len(self.items)


@dataclass
class ExpirySummary:
    """Structured expiry dashboard for an organisation."""
    organization_id: uuid.UUID
    as_of_date: date
    expired: list[ComplianceItem]
    expiring_30: list[ComplianceItem]
    expiring_60: list[ComplianceItem]
    expiring_90: list[ComplianceItem]

    @property
    def total_at_risk(self) -> int:
        seen = {i.id for i in self.expired}
        count = len(self.expired)
        for items in (self.expiring_30, self.expiring_60, self.expiring_90):
            for i in items:
                if i.id not in seen:
                    seen.add(i.id)
                    count += 1
        return count


# ------------------------------------------------------------------ #
# AuditPack dataclass
# ------------------------------------------------------------------ #

@dataclass
class AuditPackEntry:
    """One row in an audit-pack metadata list."""
    compliance_item_id: uuid.UUID
    title: str
    requirement_type: str
    standard: str | None
    status: str
    expiry_date: date | None
    days_until_expiry: int | None
    has_document: bool
    document_file_name: str | None
    asset_id: uuid.UUID | None
    site_id: uuid.UUID | None


# ------------------------------------------------------------------ #
# ComplianceService
# ------------------------------------------------------------------ #

class ComplianceService:
    def __init__(
        self,
        asset_repo: CustomerAssetRepository,
        item_repo: ComplianceItemRepository,
        event_repo: ComplianceEventRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._assets = asset_repo
        self._items = item_repo
        self._events = event_repo
        self._audit = audit_repo

    # ------------------------------------------------------------------ #
    # Customer Assets
    # ------------------------------------------------------------------ #

    async def create_asset(
        self,
        *,
        actor: CurrentUser,
        data: CreateAssetInput,
    ) -> CustomerAsset:
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, data.organization_id)

        asset = await self._assets.create(
            organization_id=data.organization_id,
            site_id=data.site_id,
            product_id=data.product_id,
            name=data.name,
            asset_code=data.asset_code,
            asset_type=data.asset_type,
            description=data.description,
            manufacturer=data.manufacturer,
            model_number=data.model_number,
            serial_number=data.serial_number,
            location_detail=data.location_detail,
            commissioned_date=data.commissioned_date,
            notes=data.notes,
            is_active=True,
            created_by=actor.user_uuid,
        )

        await self._audit.log(
            action="asset.created",
            entity_type="customer_asset",
            entity_id=str(asset.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=data.organization_id,
            description=f"Asset '{data.name}' ({data.asset_type}) created",
            after_state={"name": data.name, "asset_type": data.asset_type},
        )

        log.info("asset_created", asset_id=str(asset.id), org=str(data.organization_id))
        return asset

    async def update_asset(
        self,
        *,
        actor: CurrentUser,
        asset_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: UpdateAssetInput,
    ) -> CustomerAsset:
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        asset = await self._assets.get_for_org(asset_id, organization_id)

        if data.name is not None:
            asset.name = data.name
        if data.asset_type is not None:
            asset.asset_type = data.asset_type
        if data.site_id is not None:
            asset.site_id = data.site_id
        if data.asset_code is not None:
            asset.asset_code = data.asset_code
        if data.description is not None:
            asset.description = data.description
        if data.manufacturer is not None:
            asset.manufacturer = data.manufacturer
        if data.model_number is not None:
            asset.model_number = data.model_number
        if data.serial_number is not None:
            asset.serial_number = data.serial_number
        if data.location_detail is not None:
            asset.location_detail = data.location_detail
        if data.commissioned_date is not None:
            asset.commissioned_date = data.commissioned_date
        if data.decommissioned_date is not None:
            asset.decommissioned_date = data.decommissioned_date
        if data.is_active is not None:
            asset.is_active = data.is_active
        if data.notes is not None:
            asset.notes = data.notes

        asset = await self._assets.save(asset)

        await self._audit.log(
            action="asset.updated",
            entity_type="customer_asset",
            entity_id=str(asset_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Asset '{asset.name}' updated",
        )
        return asset

    async def list_assets(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        site_id: uuid.UUID | None = None,
        asset_type: str | None = None,
        active_only: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CustomerAsset], int]:
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        return await self._assets.list_for_org(
            organization_id,
            site_id=site_id,
            asset_type=asset_type,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )

    async def get_asset(
        self,
        *,
        actor: CurrentUser,
        asset_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> CustomerAsset:
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._assets.get_for_org(asset_id, organization_id)

    # ------------------------------------------------------------------ #
    # Compliance Items
    # ------------------------------------------------------------------ #

    async def create_item(
        self,
        *,
        actor: CurrentUser,
        data: CreateComplianceItemInput,
    ) -> ComplianceItem:
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, data.organization_id)

        item = await self._items.create(
            organization_id=data.organization_id,
            asset_id=data.asset_id,
            site_id=data.site_id,
            product_id=data.product_id,
            order_id=data.order_id,
            requirement_type=data.requirement_type,
            category=data.category,
            title=data.title,
            reference_number=data.reference_number,
            issuing_body=data.issuing_body,
            standard=data.standard,
            description=data.description,
            status=DocumentStatus.ACTIVE,
            issued_date=data.issued_date,
            expiry_date=data.expiry_date,
            renewal_frequency_days=data.renewal_frequency_days,
            renewal_reminder_days=data.renewal_reminder_days,
            notes=data.notes,
            created_by=actor.user_uuid,
        )

        await self._events.append_event(
            compliance_item_id=item.id,
            event_type=ComplianceEventType.ITEM_CREATED,
            description=f"Compliance item '{data.title}' created",
            actor_user_id=actor.user_uuid,
        )

        await self._audit.log(
            action="compliance_item.created",
            entity_type="compliance_item",
            entity_id=str(item.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=data.organization_id,
            description=f"Compliance item '{data.title}' ({data.requirement_type}) created",
            after_state={
                "title": data.title,
                "requirement_type": data.requirement_type,
                "expiry_date": str(data.expiry_date) if data.expiry_date else None,
                "status": DocumentStatus.ACTIVE,
            },
        )

        log.info(
            "compliance_item_created",
            item_id=str(item.id),
            org=str(data.organization_id),
            expiry=str(data.expiry_date) if data.expiry_date else None,
        )
        return item

    async def update_item(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: UpdateComplianceItemInput,
    ) -> ComplianceItem:
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        item = await self._items.get_for_org(item_id, organization_id)
        before_status = item.status

        if data.title is not None:
            item.title = data.title
        if data.requirement_type is not None:
            item.requirement_type = data.requirement_type
        if data.category is not None:
            item.category = data.category
        if data.reference_number is not None:
            item.reference_number = data.reference_number
        if data.issuing_body is not None:
            item.issuing_body = data.issuing_body
        if data.standard is not None:
            item.standard = data.standard
        if data.description is not None:
            item.description = data.description
        if data.issued_date is not None:
            item.issued_date = data.issued_date
        if data.expiry_date is not None:
            item.expiry_date = data.expiry_date
        if data.renewal_frequency_days is not None:
            item.renewal_frequency_days = data.renewal_frequency_days
        if data.renewal_reminder_days is not None:
            item.renewal_reminder_days = data.renewal_reminder_days
        if data.notes is not None:
            item.notes = data.notes
        if data.status is not None:
            _validate_status_value(data.status)
            item.status = data.status

        item = await self._items.save(item)

        # Append event if status changed
        if data.status and data.status != before_status:
            await self._events.append_event(
                compliance_item_id=item_id,
                event_type=ComplianceEventType.STATUS_CHANGED,
                description=f"Status changed: {before_status} → {data.status}",
                actor_user_id=actor.user_uuid,
                metadata={"from": before_status, "to": data.status},
            )

        await self._audit.log(
            action="compliance_item.updated",
            entity_type="compliance_item",
            entity_id=str(item_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Compliance item '{item.title}' updated",
            before_state={"status": before_status},
            after_state={
                "status": item.status,
                "expiry_date": str(item.expiry_date) if item.expiry_date else None,
            },
        )
        return item

    async def archive_item(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> ComplianceItem:
        actor.require(Permission.COMPLIANCE_MANAGE)

        item = await self._items.get_for_org(item_id, organization_id)
        before_status = item.status
        item.status = DocumentStatus.ARCHIVED
        item = await self._items.save(item)

        await self._events.append_event(
            compliance_item_id=item_id,
            event_type=ComplianceEventType.ITEM_ARCHIVED,
            description="Compliance item archived",
            actor_user_id=actor.user_uuid,
        )

        await self._audit.log(
            action="compliance_item.archived",
            entity_type="compliance_item",
            entity_id=str(item_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Compliance item '{item.title}' archived",
            before_state={"status": before_status},
            after_state={"status": DocumentStatus.ARCHIVED},
        )
        return item

    async def get_item(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> ComplianceItem:
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._items.get_for_org(item_id, organization_id)

    async def list_items(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        status: str | None = None,
        asset_id: uuid.UUID | None = None,
        site_id: uuid.UUID | None = None,
        requirement_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[ComplianceItem], int]:
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        return await self._items.list_for_org(
            organization_id,
            status=status,
            asset_id=asset_id,
            site_id=site_id,
            requirement_type=requirement_type,
            limit=limit,
            offset=offset,
        )

    # ------------------------------------------------------------------ #
    # Link document to compliance item
    # ------------------------------------------------------------------ #

    async def link_document(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: LinkDocumentInput,
    ) -> ComplianceItem:
        """
        Link an uploaded document to a compliance item.

        The file must already be uploaded via DocumentService/StorageAdapter.
        This method records the storage key and metadata on the item.
        """
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        item = await self._items.get_for_org(item_id, organization_id)
        item.document_file_key = data.document_file_key
        item.document_file_name = data.document_file_name
        item.document_mime_type = data.document_mime_type
        item.document_file_size_bytes = data.document_file_size_bytes
        item = await self._items.save(item)

        await self._events.append_event(
            compliance_item_id=item_id,
            event_type=ComplianceEventType.DOCUMENT_ATTACHED,
            description=f"Document '{data.document_file_name}' linked",
            actor_user_id=actor.user_uuid,
            metadata={"file_key": data.document_file_key, "file_name": data.document_file_name},
        )

        await self._audit.log(
            action="compliance_item.document_linked",
            entity_type="compliance_item",
            entity_id=str(item_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Document '{data.document_file_name}' linked to compliance item",
            after_state={"document_file_key": data.document_file_key},
        )

        log.info("compliance_doc_linked", item_id=str(item_id), file=data.document_file_name)
        return item

    # ------------------------------------------------------------------ #
    # Expiry tracking
    # ------------------------------------------------------------------ #

    async def get_expiry_summary(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
    ) -> ExpirySummary:
        """
        Compute the expiry dashboard for an organisation.

        Returns structured lists of:
          - expired items (expiry_date < today AND status=active)
          - expiring within 30 days
          - expiring within 60 days
          - expiring within 90 days

        Expiring windows are exclusive (i.e., "expiring 60" does NOT include
        items already in "expiring 30" — the categories are distinct).
        """
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        today = date.today()
        expired = await self._items.list_expired_for_org(organization_id)
        expiring_90 = await self._items.list_expiring_for_org(
            organization_id, within_days=90
        )

        # Partition into exclusive windows
        expired_ids = {i.id for i in expired}
        exp_30, exp_60, exp_90 = [], [], []
        for item in expiring_90:
            if item.id in expired_ids:
                continue
            if item.expiry_date is None:
                continue
            days = (item.expiry_date - today).days
            if days <= 30:
                exp_30.append(item)
            elif days <= 60:
                exp_60.append(item)
            else:
                exp_90.append(item)

        return ExpirySummary(
            organization_id=organization_id,
            as_of_date=today,
            expired=expired,
            expiring_30=exp_30,
            expiring_60=exp_60,
            expiring_90=exp_90,
        )

    async def list_expiring(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        within_days: int = 90,
        include_expired: bool = True,
    ) -> list[ComplianceItem]:
        """List items expiring within `within_days`, optionally including already-expired."""
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        return await self._items.list_expiring_for_org(
            organization_id,
            within_days=within_days,
            include_expired=include_expired,
        )

    # ------------------------------------------------------------------ #
    # Compliance Events
    # ------------------------------------------------------------------ #

    async def create_event(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: CreateEventInput,
    ) -> ComplianceEvent:
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        # Verify item exists and belongs to org
        await self._items.get_for_org(item_id, organization_id)

        event = await self._events.append_event(
            compliance_item_id=item_id,
            event_type=data.event_type,
            description=data.description,
            actor_user_id=actor.user_uuid,
            due_date=data.due_date,
            metadata=data.metadata,
        )

        log.info(
            "compliance_event_created",
            item_id=str(item_id),
            event_type=data.event_type,
        )
        return event

    async def mark_event_completed(
        self,
        *,
        actor: CurrentUser,
        event_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> ComplianceEvent:
        actor.require(Permission.COMPLIANCE_WRITE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        event = await self._events.get_by_id(event_id)
        if event.is_completed:
            return event  # idempotent

        # Verify the compliance item belongs to this org
        await self._items.get_for_org(event.compliance_item_id, organization_id)

        event = await self._events.complete_event(event, completed_by=actor.user_uuid)

        await self._audit.log(
            action="compliance_event.completed",
            entity_type="compliance_event",
            entity_id=str(event_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description="Compliance event marked completed",
        )

        log.info("compliance_event_completed", event_id=str(event_id), actor=actor.user_id)
        return event

    async def list_events(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> list[ComplianceEvent]:
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        await self._items.get_for_org(item_id, organization_id)
        return await self._events.list_for_item(item_id)

    # ------------------------------------------------------------------ #
    # Audit-pack metadata
    # ------------------------------------------------------------------ #

    async def generate_audit_pack(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        site_id: uuid.UUID | None = None,
        asset_id: uuid.UUID | None = None,
    ) -> list[AuditPackEntry]:
        """
        Generate an audit-pack: a flat metadata list of all compliance items
        with their document status, expiry, and standard references.

        This is deterministic — no AI involved. An HSE manager can use this
        to assemble a compliance dossier for an external auditor.

        Returns items sorted by: expired first, then expiry_date ascending.
        """
        actor.require(Permission.COMPLIANCE_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        items_raw, _ = await self._items.list_for_org(
            organization_id,
            site_id=site_id,
            asset_id=asset_id,
            limit=500,
            offset=0,
        )

        today = date.today()
        entries: list[AuditPackEntry] = []
        for item in items_raw:
            if item.status == DocumentStatus.ARCHIVED:
                continue

            days_until = None
            if item.expiry_date:
                days_until = (item.expiry_date - today).days

            entries.append(
                AuditPackEntry(
                    compliance_item_id=item.id,
                    title=item.title,
                    requirement_type=item.requirement_type,
                    standard=item.standard,
                    status=item.status,
                    expiry_date=item.expiry_date,
                    days_until_expiry=days_until,
                    has_document=item.document_file_key is not None,
                    document_file_name=item.document_file_name,
                    asset_id=item.asset_id,
                    site_id=item.site_id,
                )
            )

        # Sort: expired first (days_until < 0), then ascending by days_until
        entries.sort(key=lambda e: (
            0 if (e.days_until_expiry is not None and e.days_until_expiry < 0) else 1,
            e.days_until_expiry if e.days_until_expiry is not None else 9999,
        ))

        log.info(
            "audit_pack_generated",
            org=str(organization_id),
            item_count=len(entries),
            actor=actor.user_id,
        )
        return entries


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _validate_status_value(status: str) -> None:
    valid = {s.value for s in DocumentStatus}
    if status not in valid:
        raise BusinessRuleError(
            f"Invalid status {status!r}. Valid: {sorted(valid)}",
            details={"status": status},
        )


def compute_days_until_expiry(expiry_date: date | None) -> int | None:
    """Return days until expiry (negative if already expired)."""
    if expiry_date is None:
        return None
    return (expiry_date - date.today()).days
