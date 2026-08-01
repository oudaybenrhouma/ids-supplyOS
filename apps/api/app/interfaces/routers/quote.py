"""
Quote router — commercial quote workflow endpoints.

IDS internal endpoints (QUOTE_CREATE / QUOTE_APPROVE / QUOTE_SEND):
  POST   /quotes                       — create draft quote
  GET    /quotes                       — list all quotes with filters
  GET    /quotes/{id}                  — get quote with internal fields
  PATCH  /quotes/{id}                  — update DRAFT quote
  PUT    /quotes/{id}/lines            — replace all line items (DRAFT only)
  POST   /quotes/{id}/submit-approval  — submit for internal approval
  POST   /quotes/{id}/approve          — approve (QUOTE_APPROVE)
  POST   /quotes/{id}/send             — send to customer + generate PDF
  POST   /quotes/{id}/expire           — mark as expired (QUOTE_SEND)
  POST   /quotes/{id}/cancel           — cancel non-terminal quote

Customer endpoints (QUOTE_READ_OWN / QUOTE_ACCEPT):
  GET    /quotes                       — list own org's quotes
  GET    /quotes/{id}                  — view sent/accepted/rejected quote
  POST   /quotes/{id}/accept           — accept a SENT quote → creates Order
  POST   /quotes/{id}/reject           — reject a SENT quote

Security:
  - Schema selection (public vs internal) based on actor.is_ids_internal
  - Cost/margin fields NEVER in public schema — structurally enforced
  - Customer cannot create, approve, send, or expire quotes
  - Customer accept requires QUOTE_ACCEPT; IDS cannot accept on customer's behalf
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends, Query, Request, status

from app.application.services.quote_service import (
    CreateQuoteInput,
    QuoteLineInput,
    QuoteService,
    UpdateQuoteInput,
)
from app.core.config import get_settings
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.quote_repository import (
    OrderRepository,
    QuoteDocumentRepository,
    QuoteItemRepository,
    QuoteRepository,
)
from app.infrastructure.database.repositories.rfq_repository import RFQRepository
from app.infrastructure.storage.s3 import S3StorageAdapter
from app.interfaces.schemas.quote import (
    AcceptQuoteResponse,
    CancelQuoteRequest,
    CreateQuoteRequest,
    OrderCreatedSchema,
    QuoteInternalSchema,
    QuoteListItemSchema,
    QuotePublicSchema,
    RejectQuoteRequest,
    SetQuoteLinesRequest,
    UpdateQuoteRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/quotes", tags=["Quotes"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_quote_service(session: DbSession) -> QuoteService:
    settings = get_settings()
    storage = S3StorageAdapter(
        endpoint=settings.storage_endpoint,
        access_key=settings.storage_access_key,
        secret_key=settings.storage_secret_key,
        region=settings.storage_region,
        use_ssl=settings.storage_use_ssl,
    )
    return QuoteService(
        quote_repo=QuoteRepository(session),
        item_repo=QuoteItemRepository(session),
        doc_repo=QuoteDocumentRepository(session),
        order_repo=OrderRepository(session),
        rfq_repo=RFQRepository(session),
        audit_repo=AuditRepository(session),
        storage=storage,
        documents_bucket=settings.storage_bucket_documents,
    )


QuoteServiceDep = Annotated[QuoteService, Depends(_get_quote_service)]


# ------------------------------------------------------------------ #
# Schema selector
# ------------------------------------------------------------------ #

def _quote_schema(quote: Any, actor: Any) -> QuotePublicSchema | QuoteInternalSchema:
    if actor.is_ids_internal:
        return QuoteInternalSchema.model_validate(quote)
    # Customers get public schema — items use QuoteItemPublicSchema (no cost/margin)
    return QuotePublicSchema.model_validate(quote)


# ------------------------------------------------------------------ #
# Create draft quote (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a draft quote (IDS internal only)",
)
async def create_quote(
    body: CreateQuoteRequest,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_CREATE),
) -> QuotePublicSchema | QuoteInternalSchema:
    lines = None
    if body.lines:
        lines = [
            QuoteLineInput(
                product_description=l.product_description,
                quantity=l.quantity,
                unit_price=l.unit_price,
                unit_of_measure=l.unit_of_measure,
                product_id=l.product_id,
                rfq_item_id=l.rfq_item_id,
                discount_pct=l.discount_pct,
                notes=l.notes,
                sort_order=l.sort_order,
                unit_cost=l.unit_cost,
                line_margin=l.line_margin,
            )
            for l in body.lines
        ]

    quote = await svc.create_quote(
        actor=actor,
        data=CreateQuoteInput(
            organization_id=body.organization_id,
            rfq_id=body.rfq_id,
            customer_reference=body.customer_reference,
            currency=body.currency,
            tax_rate=body.tax_rate,
            payment_terms=body.payment_terms,
            delivery_terms=body.delivery_terms,
            delivery_days=body.delivery_days,
            validity_days=body.validity_days,
            notes_to_customer=body.notes_to_customer,
            internal_notes=body.internal_notes,
            lines=lines,
        ),
    )
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# List quotes
# ------------------------------------------------------------------ #

@router.get(
    "",
    response_model=Page[QuoteListItemSchema],
    summary="List quotes",
)
async def list_quotes(
    actor: AuthUser,
    svc: QuoteServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    status_filter: str | None = Query(None, alias="status"),
    organization_id: uuid.UUID | None = Query(None),
    rfq_id: uuid.UUID | None = Query(None),
) -> Page[QuoteListItemSchema]:
    if actor.is_customer:
        actor.require(Permission.QUOTE_READ_OWN)
    else:
        actor.require(Permission.QUOTE_READ_ALL)

    items, total = await svc.list_quotes(
        actor=actor,
        status=status_filter,
        organization_id=organization_id if actor.is_ids_internal else None,
        rfq_id=rfq_id if actor.is_ids_internal else None,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    schemas = [QuoteListItemSchema.model_validate(q) for q in items]
    return paginate(schemas, total, pagination)


# ------------------------------------------------------------------ #
# Get single quote
# ------------------------------------------------------------------ #

@router.get(
    "/{quote_id}",
    summary="Get quote detail",
)
async def get_quote(
    quote_id: uuid.UUID,
    actor: AuthUser,
    svc: QuoteServiceDep,
) -> QuotePublicSchema | QuoteInternalSchema:
    if actor.is_customer:
        actor.require(Permission.QUOTE_READ_OWN)
    else:
        actor.require(Permission.QUOTE_READ_ALL)

    quote = await svc.get_quote(actor=actor, quote_id=quote_id)
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Update DRAFT quote (IDS only)
# ------------------------------------------------------------------ #

@router.patch(
    "/{quote_id}",
    summary="Update a draft quote (IDS internal only)",
)
async def update_quote(
    quote_id: uuid.UUID,
    body: UpdateQuoteRequest,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_CREATE),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.update_quote(
        actor=actor,
        quote_id=quote_id,
        data=UpdateQuoteInput(
            customer_reference=body.customer_reference,
            currency=body.currency,
            tax_rate=body.tax_rate,
            payment_terms=body.payment_terms,
            delivery_terms=body.delivery_terms,
            delivery_days=body.delivery_days,
            validity_days=body.validity_days,
            notes_to_customer=body.notes_to_customer,
            internal_notes=body.internal_notes,
        ),
    )
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Set lines (full replace — DRAFT only)
# ------------------------------------------------------------------ #

@router.put(
    "/{quote_id}/lines",
    summary="Replace all line items on a DRAFT quote (IDS only)",
)
async def set_lines(
    quote_id: uuid.UUID,
    body: SetQuoteLinesRequest,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_CREATE),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.set_lines(
        actor=actor,
        quote_id=quote_id,
        lines=[
            QuoteLineInput(
                product_description=l.product_description,
                quantity=l.quantity,
                unit_price=l.unit_price,
                unit_of_measure=l.unit_of_measure,
                product_id=l.product_id,
                rfq_item_id=l.rfq_item_id,
                discount_pct=l.discount_pct,
                notes=l.notes,
                sort_order=l.sort_order,
                unit_cost=l.unit_cost,
                line_margin=l.line_margin,
            )
            for l in body.lines
        ],
    )
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Submit for internal approval
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/submit-approval",
    summary="Submit quote for internal approval (IDS only)",
)
async def submit_for_approval(
    quote_id: uuid.UUID,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_CREATE),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.submit_for_approval(actor=actor, quote_id=quote_id)
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Approve
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/approve",
    summary="Approve a quote (IDS QUOTE_APPROVE permission required)",
)
async def approve_quote(
    quote_id: uuid.UUID,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_APPROVE),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.approve(actor=actor, quote_id=quote_id)
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Send to customer
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/send",
    summary="Send quote to customer (generates PDF, sets expiry)",
)
async def send_quote(
    quote_id: uuid.UUID,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_SEND),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.send_to_customer(actor=actor, quote_id=quote_id)
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Customer: accept
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/accept",
    summary="Accept a sent quote (customer only) — creates Order",
)
async def accept_quote(
    quote_id: uuid.UUID,
    actor: AuthUser,
    svc: QuoteServiceDep,
    request: Request,
    _: None = require_permission(Permission.QUOTE_ACCEPT),
) -> AcceptQuoteResponse:
    client_ip = request.client.host if request.client else None
    quote, order = await svc.accept(
        actor=actor,
        quote_id=quote_id,
        acceptance_ip=client_ip,
    )
    return AcceptQuoteResponse(
        quote=QuotePublicSchema.model_validate(quote),
        order=OrderCreatedSchema.model_validate(order),
    )


# ------------------------------------------------------------------ #
# Customer: reject
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/reject",
    summary="Reject a sent quote (customer only)",
)
async def reject_quote(
    quote_id: uuid.UUID,
    body: RejectQuoteRequest,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_ACCEPT),
) -> QuotePublicSchema:
    quote = await svc.reject(actor=actor, quote_id=quote_id, reason=body.reason)
    return QuotePublicSchema.model_validate(quote)


# ------------------------------------------------------------------ #
# Expire (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/expire",
    summary="Mark a sent quote as expired (IDS only)",
)
async def expire_quote(
    quote_id: uuid.UUID,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_SEND),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.expire(actor=actor, quote_id=quote_id)
    return _quote_schema(quote, actor)


# ------------------------------------------------------------------ #
# Cancel (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "/{quote_id}/cancel",
    summary="Cancel a non-terminal quote (IDS only)",
)
async def cancel_quote(
    quote_id: uuid.UUID,
    body: CancelQuoteRequest,
    actor: AuthUser,
    svc: QuoteServiceDep,
    _: None = require_permission(Permission.QUOTE_CREATE),
) -> QuotePublicSchema | QuoteInternalSchema:
    quote = await svc.cancel(actor=actor, quote_id=quote_id, reason=body.reason)
    return _quote_schema(quote, actor)
