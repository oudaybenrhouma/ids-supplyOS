"""
Compliance router — customer assets, compliance items, expiry tracking, audit packs.

Customer endpoints (COMPLIANCE_READ + COMPLIANCE_WRITE for mutations):
  GET    /compliance/assets                — list own org assets
  POST   /compliance/assets               — create asset (COMPLIANCE_WRITE)
  GET    /compliance/assets/{id}          — get asset
  PATCH  /compliance/assets/{id}          — update asset (COMPLIANCE_WRITE)

  GET    /compliance/items                — list own org compliance items
  POST   /compliance/items               — create item (COMPLIANCE_WRITE)
  GET    /compliance/items/{id}           — get item with events
  PATCH  /compliance/items/{id}           — update item (COMPLIANCE_WRITE)
  POST   /compliance/items/{id}/link-doc  — link document (COMPLIANCE_WRITE)
  POST   /compliance/items/{id}/archive   — archive (COMPLIANCE_MANAGE)
  GET    /compliance/items/{id}/events    — list events
  POST   /compliance/items/{id}/events    — create event (COMPLIANCE_WRITE)
  POST   /compliance/events/{id}/complete — mark event complete (COMPLIANCE_WRITE)

  GET    /compliance/expiry               — expiry dashboard / summary
  GET    /compliance/expiring             — list expiring items (flat list)
  GET    /compliance/audit-pack           — audit-pack metadata list

All endpoints require auth. Tenant isolation enforced in service via verify_org_access.
HSE customers can read + write (COMPLIANCE_READ + COMPLIANCE_WRITE).
IDS_ENGINEER / IDS_MANAGER also have COMPLIANCE_MANAGE (archive).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.compliance_service import (
    ComplianceService,
    CreateAssetInput,
    CreateComplianceItemInput,
    CreateEventInput,
    LinkDocumentInput,
    UpdateAssetInput,
    UpdateComplianceItemInput,
)
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.compliance_repository import (
    ComplianceEventRepository,
    ComplianceItemRepository,
    CustomerAssetRepository,
)
from app.interfaces.schemas.compliance import (
    AuditPackEntrySchema,
    AuditPackResponse,
    ComplianceEventSchema,
    ComplianceItemSchema,
    CreateAssetRequest,
    CreateComplianceItemRequest,
    CreateEventRequest,
    CustomerAssetSchema,
    ExpirySummarySchema,
    LinkDocumentRequest,
    UpdateAssetRequest,
    UpdateComplianceItemRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/compliance", tags=["Compliance"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_compliance_service(session: DbSession) -> ComplianceService:
    return ComplianceService(
        asset_repo=CustomerAssetRepository(session),
        item_repo=ComplianceItemRepository(session),
        event_repo=ComplianceEventRepository(session),
        audit_repo=AuditRepository(session),
    )


CompSvcDep = Annotated[ComplianceService, Depends(_get_compliance_service)]


# ================================================================== #
# ASSETS
# ================================================================== #

@router.post(
    "/assets",
    status_code=status.HTTP_201_CREATED,
    response_model=CustomerAssetSchema,
    summary="Create a customer asset",
)
async def create_asset(
    body: CreateAssetRequest,
    actor: AuthUser,
    svc: CompSvcDep,
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> CustomerAssetSchema:
    asset = await svc.create_asset(
        actor=actor,
        data=CreateAssetInput(
            organization_id=body.organization_id,
            name=body.name,
            asset_type=body.asset_type,
            site_id=body.site_id,
            product_id=body.product_id,
            asset_code=body.asset_code,
            description=body.description,
            manufacturer=body.manufacturer,
            model_number=body.model_number,
            serial_number=body.serial_number,
            location_detail=body.location_detail,
            commissioned_date=body.commissioned_date,
            notes=body.notes,
        ),
    )
    return CustomerAssetSchema.model_validate(asset)


@router.get(
    "/assets",
    response_model=Page[CustomerAssetSchema],
    summary="List assets for an organisation",
)
async def list_assets(
    actor: AuthUser,
    svc: CompSvcDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID = Query(...),
    site_id: uuid.UUID | None = Query(None),
    asset_type: str | None = Query(None),
    active_only: bool = Query(True),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> Page[CustomerAssetSchema]:
    items, total = await svc.list_assets(
        actor=actor,
        organization_id=organization_id,
        site_id=site_id,
        asset_type=asset_type,
        active_only=active_only,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate([CustomerAssetSchema.model_validate(a) for a in items], total, pagination)


@router.get(
    "/assets/{asset_id}",
    response_model=CustomerAssetSchema,
    summary="Get a customer asset",
)
async def get_asset(
    asset_id: uuid.UUID,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> CustomerAssetSchema:
    asset = await svc.get_asset(
        actor=actor, asset_id=asset_id, organization_id=organization_id
    )
    return CustomerAssetSchema.model_validate(asset)


@router.patch(
    "/assets/{asset_id}",
    response_model=CustomerAssetSchema,
    summary="Update a customer asset",
)
async def update_asset(
    asset_id: uuid.UUID,
    body: UpdateAssetRequest,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> CustomerAssetSchema:
    asset = await svc.update_asset(
        actor=actor,
        asset_id=asset_id,
        organization_id=organization_id,
        data=UpdateAssetInput(
            name=body.name,
            asset_type=body.asset_type,
            site_id=body.site_id,
            asset_code=body.asset_code,
            description=body.description,
            manufacturer=body.manufacturer,
            model_number=body.model_number,
            serial_number=body.serial_number,
            location_detail=body.location_detail,
            commissioned_date=body.commissioned_date,
            decommissioned_date=body.decommissioned_date,
            is_active=body.is_active,
            notes=body.notes,
        ),
    )
    return CustomerAssetSchema.model_validate(asset)


# ================================================================== #
# COMPLIANCE ITEMS
# ================================================================== #

@router.post(
    "/items",
    status_code=status.HTTP_201_CREATED,
    response_model=ComplianceItemSchema,
    summary="Create a compliance item",
)
async def create_item(
    body: CreateComplianceItemRequest,
    actor: AuthUser,
    svc: CompSvcDep,
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> ComplianceItemSchema:
    item = await svc.create_item(
        actor=actor,
        data=CreateComplianceItemInput(
            organization_id=body.organization_id,
            requirement_type=body.requirement_type,
            title=body.title,
            asset_id=body.asset_id,
            site_id=body.site_id,
            product_id=body.product_id,
            order_id=body.order_id,
            category=body.category,
            reference_number=body.reference_number,
            issuing_body=body.issuing_body,
            standard=body.standard,
            description=body.description,
            issued_date=body.issued_date,
            expiry_date=body.expiry_date,
            renewal_frequency_days=body.renewal_frequency_days,
            renewal_reminder_days=body.renewal_reminder_days,
            notes=body.notes,
        ),
    )
    return ComplianceItemSchema.from_orm_with_computed(item)


@router.get(
    "/items",
    response_model=Page[ComplianceItemSchema],
    summary="List compliance items for an organisation",
)
async def list_items(
    actor: AuthUser,
    svc: CompSvcDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID = Query(...),
    status_filter: str | None = Query(None, alias="status"),
    asset_id: uuid.UUID | None = Query(None),
    site_id: uuid.UUID | None = Query(None),
    requirement_type: str | None = Query(None),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> Page[ComplianceItemSchema]:
    items, total = await svc.list_items(
        actor=actor,
        organization_id=organization_id,
        status=status_filter,
        asset_id=asset_id,
        site_id=site_id,
        requirement_type=requirement_type,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    schemas = [ComplianceItemSchema.from_orm_with_computed(i) for i in items]
    return paginate(schemas, total, pagination)


@router.get(
    "/items/{item_id}",
    response_model=ComplianceItemSchema,
    summary="Get a compliance item",
)
async def get_item(
    item_id: uuid.UUID,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> ComplianceItemSchema:
    item = await svc.get_item(
        actor=actor, item_id=item_id, organization_id=organization_id
    )
    return ComplianceItemSchema.from_orm_with_computed(item)


@router.patch(
    "/items/{item_id}",
    response_model=ComplianceItemSchema,
    summary="Update a compliance item",
)
async def update_item(
    item_id: uuid.UUID,
    body: UpdateComplianceItemRequest,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> ComplianceItemSchema:
    item = await svc.update_item(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        data=UpdateComplianceItemInput(
            title=body.title,
            requirement_type=body.requirement_type,
            category=body.category,
            reference_number=body.reference_number,
            issuing_body=body.issuing_body,
            standard=body.standard,
            description=body.description,
            issued_date=body.issued_date,
            expiry_date=body.expiry_date,
            renewal_frequency_days=body.renewal_frequency_days,
            renewal_reminder_days=body.renewal_reminder_days,
            status=body.status,
            notes=body.notes,
        ),
    )
    return ComplianceItemSchema.from_orm_with_computed(item)


@router.post(
    "/items/{item_id}/link-doc",
    response_model=ComplianceItemSchema,
    summary="Link an uploaded document to a compliance item",
    description=(
        "The file must already be uploaded via POST /api/v1/documents/upload. "
        "This endpoint records the storage key and metadata on the item."
    ),
)
async def link_document(
    item_id: uuid.UUID,
    body: LinkDocumentRequest,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> ComplianceItemSchema:
    item = await svc.link_document(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        data=LinkDocumentInput(
            document_file_key=body.document_file_key,
            document_file_name=body.document_file_name,
            document_mime_type=body.document_mime_type,
            document_file_size_bytes=body.document_file_size_bytes,
        ),
    )
    return ComplianceItemSchema.from_orm_with_computed(item)


@router.post(
    "/items/{item_id}/archive",
    response_model=ComplianceItemSchema,
    summary="Archive a compliance item (COMPLIANCE_MANAGE required)",
)
async def archive_item(
    item_id: uuid.UUID,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_MANAGE),
) -> ComplianceItemSchema:
    item = await svc.archive_item(
        actor=actor, item_id=item_id, organization_id=organization_id
    )
    return ComplianceItemSchema.from_orm_with_computed(item)


# ================================================================== #
# EVENTS
# ================================================================== #

@router.get(
    "/items/{item_id}/events",
    response_model=list[ComplianceEventSchema],
    summary="List events for a compliance item",
)
async def list_events(
    item_id: uuid.UUID,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> list[ComplianceEventSchema]:
    events = await svc.list_events(
        actor=actor, item_id=item_id, organization_id=organization_id
    )
    return [ComplianceEventSchema.model_validate(e) for e in events]


@router.post(
    "/items/{item_id}/events",
    status_code=status.HTTP_201_CREATED,
    response_model=ComplianceEventSchema,
    summary="Create a compliance event / reminder",
)
async def create_event(
    item_id: uuid.UUID,
    body: CreateEventRequest,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> ComplianceEventSchema:
    event = await svc.create_event(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        data=CreateEventInput(
            event_type=body.event_type,
            description=body.description,
            due_date=body.due_date,
            metadata=body.metadata,
        ),
    )
    return ComplianceEventSchema.model_validate(event)


@router.post(
    "/events/{event_id}/complete",
    response_model=ComplianceEventSchema,
    summary="Mark a compliance event as completed",
)
async def complete_event(
    event_id: uuid.UUID,
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_WRITE),
) -> ComplianceEventSchema:
    event = await svc.mark_event_completed(
        actor=actor, event_id=event_id, organization_id=organization_id
    )
    return ComplianceEventSchema.model_validate(event)


# ================================================================== #
# EXPIRY DASHBOARD
# ================================================================== #

@router.get(
    "/expiry",
    response_model=ExpirySummarySchema,
    summary="Expiry dashboard — counts and items by urgency window",
    description=(
        "Returns expired items and items expiring within 30/60/90 days. "
        "Windows are exclusive (an item in 30-day is not also in 60-day). "
        "Used by the HSE compliance dashboard."
    ),
)
async def expiry_dashboard(
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> ExpirySummarySchema:
    summary = await svc.get_expiry_summary(
        actor=actor, organization_id=organization_id
    )
    return ExpirySummarySchema(
        organization_id=summary.organization_id,
        as_of_date=summary.as_of_date,
        expired_count=len(summary.expired),
        expiring_30_count=len(summary.expiring_30),
        expiring_60_count=len(summary.expiring_60),
        expiring_90_count=len(summary.expiring_90),
        total_at_risk=summary.total_at_risk,
        expired=[ComplianceItemSchema.from_orm_with_computed(i) for i in summary.expired],
        expiring_30=[ComplianceItemSchema.from_orm_with_computed(i) for i in summary.expiring_30],
        expiring_60=[ComplianceItemSchema.from_orm_with_computed(i) for i in summary.expiring_60],
        expiring_90=[ComplianceItemSchema.from_orm_with_computed(i) for i in summary.expiring_90],
    )


@router.get(
    "/expiring",
    response_model=list[ComplianceItemSchema],
    summary="Flat list of expiring compliance items",
)
async def list_expiring(
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    within_days: int = Query(90, ge=1, le=365),
    include_expired: bool = Query(True),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> list[ComplianceItemSchema]:
    items = await svc.list_expiring(
        actor=actor,
        organization_id=organization_id,
        within_days=within_days,
        include_expired=include_expired,
    )
    return [ComplianceItemSchema.from_orm_with_computed(i) for i in items]


# ================================================================== #
# AUDIT PACK
# ================================================================== #

@router.get(
    "/audit-pack",
    response_model=AuditPackResponse,
    summary="Generate audit-pack metadata list",
    description=(
        "Returns a flat, sorted metadata list of all compliance items "
        "with their document status and expiry. "
        "Expired items appear first. "
        "Use for HSE audit preparation — no AI, fully deterministic."
    ),
)
async def audit_pack(
    actor: AuthUser,
    svc: CompSvcDep,
    organization_id: uuid.UUID = Query(...),
    site_id: uuid.UUID | None = Query(None),
    asset_id: uuid.UUID | None = Query(None),
    _: None = require_permission(Permission.COMPLIANCE_READ),
) -> AuditPackResponse:
    entries = await svc.generate_audit_pack(
        actor=actor,
        organization_id=organization_id,
        site_id=site_id,
        asset_id=asset_id,
    )
    return AuditPackResponse(
        organization_id=organization_id,
        generated_at=datetime.now(tz=timezone.utc),
        entry_count=len(entries),
        entries=[
            AuditPackEntrySchema(
                compliance_item_id=e.compliance_item_id,
                title=e.title,
                requirement_type=e.requirement_type,
                standard=e.standard,
                status=e.status,
                expiry_date=e.expiry_date,
                days_until_expiry=e.days_until_expiry,
                has_document=e.has_document,
                document_file_name=e.document_file_name,
                asset_id=e.asset_id,
                site_id=e.site_id,
            )
            for e in entries
        ],
    )
