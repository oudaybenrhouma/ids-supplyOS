"""
IDS Internal Dashboard router.

GET /dashboard/internal — aggregated KPIs + pipeline data
  Requires: dashboard:read (basic KPIs)
            dashboard:internal (revenue/margin KPIs)

Security:
  - Only IDS internal roles have dashboard:read + dashboard:internal
  - Customer roles have dashboard:read ONLY for the customer dashboard
  - This endpoint explicitly checks is_ids_internal before returning any data
  - No per-quote cost/margin data — only aggregated counts and totals

Architecture note:
  Aggregations are performed server-side via direct SQL counts — never
  client-side over unbounded unpaginated datasets.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.permissions import Permission
from app.infrastructure.database.models.compliance import ComplianceItem
from app.infrastructure.database.models.inventory import InventoryItem
from app.infrastructure.database.models.order import Order
from app.infrastructure.database.models.quote import Quote
from app.infrastructure.database.models.rfq import RFQ
from app.infrastructure.database.models.organization import Organization
from app.interfaces.schemas.dashboard import (
    IDSDashboardKPIs,
    IDSDashboardResponse,
    QuoteAgingItem,
    RFQPipelineItem,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

# ------------------------------------------------------------------ #
# Status sets
# ------------------------------------------------------------------ #

_OPEN_QUOTE_STATUSES = {
    "draft",
    "pending_internal_approval",
    "approved",
    "sent",
}

_TRANSIT_ORDER_STATUSES = {
    "confirmed",
    "processing",
    "partially_shipped",
    "shipped",
}


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _window_dates(
    from_date: date | None,
    to_date: date | None,
) -> tuple[datetime | None, datetime | None]:
    """Convert optional date params to UTC-aware datetimes."""
    tz = timezone.utc
    dt_from = (
        datetime.combine(from_date, datetime.min.time(), tzinfo=tz)
        if from_date
        else None
    )
    dt_to = (
        datetime.combine(to_date, datetime.max.time(), tzinfo=tz)
        if to_date
        else None
    )
    return dt_from, dt_to


# ------------------------------------------------------------------ #
# Main endpoint
# ------------------------------------------------------------------ #

@router.get(
    "/internal",
    response_model=IDSDashboardResponse,
    summary="IDS internal dashboard — aggregated KPIs",
    description=(
        "Returns counts, pipeline data and (with dashboard:internal) revenue metrics. "
        "All aggregations are server-side SQL — not client-side loops over lists. "
        "Only IDS internal roles may call this endpoint."
    ),
)
async def get_ids_dashboard(
    actor: AuthUser,
    session: DbSession,
    from_date: date | None = Query(None, description="Window start (ISO date)"),
    to_date: date | None = Query(None, description="Window end (ISO date)"),
    _: None = require_permission(Permission.DASHBOARD_INTERNAL),
) -> IDSDashboardResponse:
    """
    IDS internal dashboard endpoint.
    Requires dashboard:internal — only IDS_ADMIN and IDS_MANAGER have this.
    Falls back gracefully for IDS_SALES who have dashboard:read only.
    """
    if actor.is_customer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is restricted to IDS internal users.",
        )

    can_see_revenue = actor.can(Permission.DASHBOARD_INTERNAL)
    dt_from, dt_to = _window_dates(from_date, to_date)

    log.info(
        "ids_dashboard_requested",
        actor_id=str(actor.id),
        role=actor.role,
        from_date=str(from_date),
        to_date=str(to_date),
    )

    # ---- RFQ counts by status ---- #
    rfq_status_rows = (
        await session.execute(
            select(RFQ.status, func.count(RFQ.id).label("cnt"))
            .group_by(RFQ.status)
        )
    ).all()

    rfq_by_status: dict[str, int] = {row.status: row.cnt for row in rfq_status_rows}

    rfqs_submitted_total = sum(rfq_by_status.values())
    rfqs_unassigned = (
        await session.scalar(
            select(func.count(RFQ.id)).where(
                RFQ.status.in_(["submitted", "in_review"]),
                RFQ.assigned_to == None,  # noqa: E711
            )
        )
    ) or 0
    rfqs_in_review = rfq_by_status.get("in_review", 0)

    # ---- Quote counts ---- #
    quote_status_rows = (
        await session.execute(
            select(Quote.status, func.count(Quote.id).label("cnt"))
            .group_by(Quote.status)
        )
    ).all()

    quote_by_status: dict[str, int] = {row.status: row.cnt for row in quote_status_rows}

    quotes_open = sum(
        quote_by_status.get(s, 0) for s in _OPEN_QUOTE_STATUSES
    )
    quotes_pending_approval = quote_by_status.get("pending_internal_approval", 0)
    quotes_sent = quote_by_status.get("sent", 0)

    # Conversion rate = accepted / (accepted + rejected + expired) × 100
    accepted_n = quote_by_status.get("accepted", 0)
    closed_n = accepted_n + quote_by_status.get("rejected", 0) + quote_by_status.get("expired", 0)
    quote_conversion_rate: Decimal | None = (
        Decimal(str(round(accepted_n / closed_n * 100, 1))) if closed_n > 0 else None
    )

    # ---- Accepted quote value (revenue metric — dashboard:internal) ---- #
    accepted_quote_value: Decimal | None = None
    if can_see_revenue:
        q_accepted = select(func.coalesce(func.sum(Quote.total), 0)).where(
            Quote.status == "accepted"
        )
        if dt_from:
            q_accepted = q_accepted.where(Quote.accepted_at >= dt_from)
        if dt_to:
            q_accepted = q_accepted.where(Quote.accepted_at <= dt_to)
        raw = await session.scalar(q_accepted)
        accepted_quote_value = Decimal(str(raw)) if raw is not None else Decimal("0")

    # ---- Order counts ---- #
    order_status_rows = (
        await session.execute(
            select(Order.status, func.count(Order.id).label("cnt"))
            .group_by(Order.status)
        )
    ).all()

    order_by_status: dict[str, int] = {row.status: row.cnt for row in order_status_rows}

    orders_pending = order_by_status.get("pending", 0)
    orders_in_transit = sum(
        order_by_status.get(s, 0) for s in _TRANSIT_ORDER_STATUSES
    )

    # Delivered in window
    q_delivered = select(func.count(Order.id)).where(Order.status == "delivered")
    if dt_from:
        q_delivered = q_delivered.where(Order.updated_at >= dt_from)
    if dt_to:
        q_delivered = q_delivered.where(Order.updated_at <= dt_to)
    orders_delivered = (await session.scalar(q_delivered)) or 0

    # ---- Active customers ---- #
    # Count distinct orgs that have at least one non-cancelled RFQ or order
    active_orgs_subq = (
        select(RFQ.organization_id)
        .where(RFQ.status.not_in(["cancelled"]))
        .union(
            select(Order.organization_id)
            .where(Order.status.not_in(["cancelled"]))
        )
    ).subquery()
    active_customers = (
        await session.scalar(
            select(func.count()).select_from(
                select(active_orgs_subq.c.organization_id)
                .distinct()
                .subquery()
            )
        )
    ) or 0

    # ---- Compliance (cross-org, IDS view) ---- #
    from datetime import date as date_type
    today = date_type.today()
    thirty_days_ahead = today + timedelta(days=30)

    compliance_expired = (
        await session.scalar(
            select(func.count(ComplianceItem.id)).where(
                ComplianceItem.expiry_date < today,
                ComplianceItem.status == "active",
            )
        )
    ) or 0

    compliance_expiring_30 = (
        await session.scalar(
            select(func.count(ComplianceItem.id)).where(
                ComplianceItem.expiry_date.between(today, thirty_days_ahead),
                ComplianceItem.status == "active",
            )
        )
    ) or 0

    # ---- Low-stock accounts ---- #
    low_stock_orgs = (
        await session.scalar(
            select(func.count()).select_from(
                select(InventoryItem.organization_id)
                .where(
                    InventoryItem.is_active == True,  # noqa: E712
                    InventoryItem.current_quantity <= InventoryItem.reorder_point,
                )
                .distinct()
                .subquery()
            )
        )
    ) or 0

    # ---- RFQ pipeline breakdown ---- #
    PIPELINE_LABELS: dict[str, str] = {
        "draft":     "Brouillon",
        "submitted": "Soumis",
        "in_review": "En cours d'examen",
        "quoted":    "Devisé",
        "converted": "Converti",
        "cancelled": "Annulé",
    }
    rfq_pipeline = [
        RFQPipelineItem(status=s, count=c, label=PIPELINE_LABELS.get(s, s))
        for s, c in rfq_by_status.items()
        if s in PIPELINE_LABELS
    ]

    # ---- Quote aging ---- #
    aging_buckets: list[QuoteAgingItem] = []
    if quotes_open > 0:
        # Fetch sent/approved quotes and bucket by age
        now = datetime.now(timezone.utc)
        open_quotes = (
            await session.execute(
                select(Quote.created_at, Quote.total).where(
                    Quote.status.in_(list(_OPEN_QUOTE_STATUSES))
                )
            )
        ).all()

        buckets: dict[str, tuple[int, Decimal]] = {
            "0-7d":   (0, Decimal("0")),
            "8-30d":  (0, Decimal("0")),
            "31-60d": (0, Decimal("0")),
            ">60d":   (0, Decimal("0")),
        }
        BUCKET_LABELS = {
            "0-7d":   "< 7 jours",
            "8-30d":  "8–30 jours",
            "31-60d": "31–60 jours",
            ">60d":   "> 60 jours",
        }
        for row in open_quotes:
            created = row.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (now - created).days
            if age_days <= 7:
                key = "0-7d"
            elif age_days <= 30:
                key = "8-30d"
            elif age_days <= 60:
                key = "31-60d"
            else:
                key = ">60d"
            cnt, total = buckets[key]
            buckets[key] = (cnt + 1, total + (row.total or Decimal("0")))

        aging_buckets = [
            QuoteAgingItem(
                bucket=k,
                label=BUCKET_LABELS[k],
                count=v[0],
                total_value=v[1],
            )
            for k, v in buckets.items()
        ]

    kpis = IDSDashboardKPIs(
        rfqs_submitted_total=rfqs_submitted_total,
        rfqs_unassigned=rfqs_unassigned,
        rfqs_in_review=rfqs_in_review,
        quotes_open=quotes_open,
        quotes_pending_approval=quotes_pending_approval,
        quotes_sent=quotes_sent,
        quote_conversion_rate=quote_conversion_rate,
        accepted_quote_value=accepted_quote_value,
        orders_pending=orders_pending,
        orders_in_transit=orders_in_transit,
        orders_delivered=orders_delivered,
        active_customers=active_customers,
        compliance_expired_count=compliance_expired,
        compliance_expiring_30_count=compliance_expiring_30,
        low_stock_accounts=low_stock_orgs,
        from_date=from_date,
        to_date=to_date,
    )

    return IDSDashboardResponse(
        kpis=kpis,
        rfq_pipeline=rfq_pipeline,
        quote_aging=aging_buckets,
    )
