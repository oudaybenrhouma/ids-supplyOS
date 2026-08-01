"""
RFQ router — Request for Quotation workflow endpoints.

Customer endpoints (require RFQ_CREATE or RFQ_READ_OWN):
  POST   /rfqs                       — create draft RFQ
  GET    /rfqs                       — list own RFQs
  GET    /rfqs/{id}                  — get RFQ detail
  PATCH  /rfqs/{id}                  — update DRAFT RFQ metadata
  PUT    /rfqs/{id}/items            — replace all line items (DRAFT only)
  POST   /rfqs/{id}/submit           — submit DRAFT RFQ
  POST   /rfqs/{id}/cancel           — cancel own DRAFT RFQ

IDS internal endpoints (require RFQ_REVIEW or RFQ_MANAGE):
  GET    /rfqs                       — list all RFQs with filters
  GET    /rfqs/{id}                  — get RFQ with internal fields
  POST   /rfqs/{id}/assign           — assign to IDS sales rep
  POST   /rfqs/{id}/status           — transition status (in_review → quoted → converted)
  POST   /rfqs/{id}/cancel           — cancel any non-terminal RFQ
  POST   /rfqs/{id}/documents        — attach document metadata to RFQ

No business logic here — all delegation to RFQService.
Schema selection (public vs internal) based on actor.is_ids_internal.
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.rfq_service import (
    CreateRFQInput,
    RFQItemInput,
    RFQService,
    UpdateRFQInput,
)
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.rfq_repository import (
    RFQDocumentRepository,
    RFQItemRepository,
    RFQRepository,
)
from app.interfaces.schemas.rfq import (
    AssignRFQRequest,
    AttachRFQDocumentRequest,
    CancelRFQRequest,
    CreateRFQRequest,
    RFQDocumentSchema,
    RFQInternalSchema,
    RFQListItemSchema,
    RFQPublicSchema,
    SetRFQItemsRequest,
    UpdateRFQRequest,
    UpdateRFQStatusRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/rfqs", tags=["RFQ"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_rfq_service(session: DbSession) -> RFQService:
    return RFQService(
        rfq_repo=RFQRepository(session),
        item_repo=RFQItemRepository(session),
        doc_repo=RFQDocumentRepository(session),
        audit_repo=AuditRepository(session),
    )


RFQServiceDep = Annotated[RFQService, Depends(_get_rfq_service)]


# ------------------------------------------------------------------ #
# Schema selector
# ------------------------------------------------------------------ #

def _rfq_schema(rfq: Any, actor: Any) -> RFQPublicSchema | RFQInternalSchema:
    """Return the correct schema based on actor role."""
    if actor.is_ids_internal:
        return RFQInternalSchema.model_validate(rfq)
    return RFQPublicSchema.model_validate(rfq)


# ------------------------------------------------------------------ #
# Create draft RFQ
# ------------------------------------------------------------------ #

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a draft RFQ",
)
async def create_rfq(
    body: CreateRFQRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
    _: None = require_permission(Permission.RFQ_CREATE),
) -> RFQPublicSchema | RFQInternalSchema:
    items = None
    if body.items:
        items = [
            RFQItemInput(
                product_description=i.product_description,
                quantity=i.quantity,
                unit_of_measure=i.unit_of_measure,
                product_id=i.product_id,
                manufacturer_part_number=i.manufacturer_part_number,
                target_price=i.target_price,
                notes=i.notes,
                sort_order=i.sort_order,
            )
            for i in body.items
        ]

    rfq = await svc.create_draft(
        actor=actor,
        data=CreateRFQInput(
            subject=body.subject,
            organization_id=body.organization_id,
            site_id=body.site_id,
            customer_reference=body.customer_reference,
            description=body.description,
            required_delivery_date=body.required_delivery_date,
            delivery_address=body.delivery_address,
            special_requirements=body.special_requirements,
            items=items,
        ),
    )
    log.info("rfq_created_endpoint", rfq_id=str(rfq.id), actor_id=actor.user_id)
    return _rfq_schema(rfq, actor)


# ------------------------------------------------------------------ #
# List RFQs
# ------------------------------------------------------------------ #

@router.get(
    "",
    response_model=Page[RFQListItemSchema],
    summary="List RFQs",
)
async def list_rfqs(
    actor: AuthUser,
    svc: RFQServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    status_filter: str | None = Query(None, alias="status"),
    organization_id: uuid.UUID | None = Query(None),
    assigned_to: uuid.UUID | None = Query(None),
) -> Page[RFQListItemSchema]:
    if actor.is_customer:
        actor.require(Permission.RFQ_READ_OWN)  # type: ignore[arg-type]
    else:
        actor.require(Permission.RFQ_READ_ALL)  # type: ignore[arg-type]

    items, total = await svc.list_rfqs(
        actor=actor,
        status=status_filter,
        organization_id=organization_id if actor.is_ids_internal else None,
        assigned_to=assigned_to if actor.is_ids_internal else None,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    schemas = [RFQListItemSchema.model_validate(r) for r in items]
    return paginate(schemas, total, pagination)


# ------------------------------------------------------------------ #
# Get single RFQ
# ------------------------------------------------------------------ #

@router.get(
    "/{rfq_id}",
    summary="Get RFQ detail",
)
async def get_rfq(
    rfq_id: uuid.UUID,
    actor: AuthUser,
    svc: RFQServiceDep,
) -> RFQPublicSchema | RFQInternalSchema:
    if actor.is_customer:
        actor.require(Permission.RFQ_READ_OWN)  # type: ignore[arg-type]
    else:
        actor.require(Permission.RFQ_READ_ALL)  # type: ignore[arg-type]

    rfq = await svc.get_rfq(actor=actor, rfq_id=rfq_id)
    return _rfq_schema(rfq, actor)


# ------------------------------------------------------------------ #
# Update DRAFT RFQ metadata
# ------------------------------------------------------------------ #

@router.patch(
    "/{rfq_id}",
    summary="Update a draft RFQ",
)
async def update_rfq(
    rfq_id: uuid.UUID,
    body: UpdateRFQRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
    _: None = require_permission(Permission.RFQ_CREATE),
) -> RFQPublicSchema | RFQInternalSchema:
    rfq = await svc.update_draft(
        actor=actor,
        rfq_id=rfq_id,
        data=UpdateRFQInput(
            subject=body.subject,
            site_id=body.site_id,
            customer_reference=body.customer_reference,
            description=body.description,
            required_delivery_date=body.required_delivery_date,
            delivery_address=body.delivery_address,
            special_requirements=body.special_requirements,
        ),
    )
    return _rfq_schema(rfq, actor)


# ------------------------------------------------------------------ #
# Set items (full replace on DRAFT)
# ------------------------------------------------------------------ #

@router.put(
    "/{rfq_id}/items",
    summary="Replace all line items on a DRAFT RFQ",
)
async def set_items(
    rfq_id: uuid.UUID,
    body: SetRFQItemsRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
    _: None = require_permission(Permission.RFQ_CREATE),
) -> RFQPublicSchema | RFQInternalSchema:
    await svc.set_items(
        actor=actor,
        rfq_id=rfq_id,
        items=[
            RFQItemInput(
                product_description=i.product_description,
                quantity=i.quantity,
                unit_of_measure=i.unit_of_measure,
                product_id=i.product_id,
                manufacturer_part_number=i.manufacturer_part_number,
                target_price=i.target_price,
                notes=i.notes,
                sort_order=i.sort_order,
            )
            for i in body.items
        ],
    )
    rfq = await svc.get_rfq(actor=actor, rfq_id=rfq_id)
    return _rfq_schema(rfq, actor)


# ------------------------------------------------------------------ #
# Submit
# ------------------------------------------------------------------ #

@router.post(
    "/{rfq_id}/submit",
    summary="Submit a draft RFQ",
)
async def submit_rfq(
    rfq_id: uuid.UUID,
    actor: AuthUser,
    svc: RFQServiceDep,
    _: None = require_permission(Permission.RFQ_CREATE),
) -> RFQPublicSchema | RFQInternalSchema:
    rfq = await svc.submit(actor=actor, rfq_id=rfq_id)
    return _rfq_schema(rfq, actor)


# ------------------------------------------------------------------ #
# Cancel
# ------------------------------------------------------------------ #

@router.post(
    "/{rfq_id}/cancel",
    summary="Cancel an RFQ",
)
async def cancel_rfq(
    rfq_id: uuid.UUID,
    body: CancelRFQRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
) -> RFQPublicSchema | RFQInternalSchema:
    if actor.is_customer:
        actor.require(Permission.RFQ_CREATE)  # type: ignore[arg-type]
    else:
        actor.require(Permission.RFQ_MANAGE)  # type: ignore[arg-type]

    rfq = await svc.cancel(actor=actor, rfq_id=rfq_id, reason=body.reason)
    return _rfq_schema(rfq, actor)


# ------------------------------------------------------------------ #
# Assign (IDS internal)
# ------------------------------------------------------------------ #

@router.post(
    "/{rfq_id}/assign",
    response_model=RFQInternalSchema,
    summary="Assign RFQ to an IDS sales rep (IDS internal only)",
)
async def assign_rfq(
    rfq_id: uuid.UUID,
    body: AssignRFQRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
    _: None = require_permission(Permission.RFQ_REVIEW),
) -> RFQInternalSchema:
    rfq = await svc.assign(actor=actor, rfq_id=rfq_id, assignee_id=body.assignee_id)
    return RFQInternalSchema.model_validate(rfq)


# ------------------------------------------------------------------ #
# Status transition (IDS internal)
# ------------------------------------------------------------------ #

@router.post(
    "/{rfq_id}/status",
    response_model=RFQInternalSchema,
    summary="Update RFQ status (IDS internal only)",
    description=(
        "Transition the RFQ to a new status. "
        "Validates the transition against the state machine. "
        "Allowed transitions: draft→submitted, submitted→in_review, "
        "in_review→quoted, quoted→converted. "
        "Any non-terminal status can transition to cancelled."
    ),
)
async def update_rfq_status(
    rfq_id: uuid.UUID,
    body: UpdateRFQStatusRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
    _: None = require_permission(Permission.RFQ_REVIEW),
) -> RFQInternalSchema:
    rfq = await svc.update_status(
        actor=actor,
        rfq_id=rfq_id,
        new_status=body.status,
        internal_notes=body.internal_notes,
    )
    return RFQInternalSchema.model_validate(rfq)


# ------------------------------------------------------------------ #
# Attach document (metadata link)
# ------------------------------------------------------------------ #

@router.post(
    "/{rfq_id}/documents",
    status_code=status.HTTP_201_CREATED,
    response_model=RFQDocumentSchema,
    summary="Attach a document to an RFQ",
    description=(
        "Attach document metadata to an RFQ. "
        "The file must already be uploaded via POST /api/v1/documents/upload first. "
        "This endpoint records the document type, title, and storage key link."
    ),
)
async def attach_document(
    rfq_id: uuid.UUID,
    body: AttachRFQDocumentRequest,
    actor: AuthUser,
    svc: RFQServiceDep,
) -> RFQDocumentSchema:
    if actor.is_customer:
        actor.require(Permission.RFQ_CREATE)  # type: ignore[arg-type]
    else:
        actor.require(Permission.RFQ_REVIEW)  # type: ignore[arg-type]

    doc = await svc.attach_document(
        actor=actor,
        rfq_id=rfq_id,
        document_type=body.document_type,
        title=body.title,
        file_key=body.file_key,
        file_name=body.file_name,
        file_size_bytes=body.file_size_bytes,
        mime_type=body.mime_type,
    )
    return RFQDocumentSchema.model_validate(doc)
