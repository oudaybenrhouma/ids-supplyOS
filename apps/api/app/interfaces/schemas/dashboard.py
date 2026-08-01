"""
IDS Internal Dashboard aggregation schemas.

Security rules:
  - All fields are IDS-internal only — never exposed to customer roles.
  - No per-line cost/margin — only aggregated totals for IDS staff.
  - Revenue figures (accepted_value) are IDS internal — DASHBOARD_INTERNAL only.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class RFQPipelineItem(BaseModel):
    """One row in the RFQ pipeline status breakdown."""
    status: str
    count: int
    label: str


class QuoteAgingItem(BaseModel):
    """One row in the quote aging bucket breakdown."""
    bucket: str          # e.g. "0-7d", "8-30d", "31-60d", ">60d"
    label: str
    count: int
    total_value: Decimal


class IDSDashboardKPIs(BaseModel):
    """
    Core KPI metrics for the IDS internal dashboard.
    Requires: dashboard:read
    Revenue/margin fields additionally require: dashboard:internal
    """
    # RFQ metrics
    rfqs_submitted_total: int
    rfqs_unassigned: int
    rfqs_in_review: int

    # Quote metrics
    quotes_open: int           # draft + pending_internal_approval + approved + sent
    quotes_pending_approval: int
    quotes_sent: int
    quote_conversion_rate: Decimal | None   # accepted / (accepted+rejected+expired) × 100

    # Revenue — requires dashboard:internal
    accepted_quote_value: Decimal | None    # sum of total for accepted quotes in window

    # Order metrics
    orders_pending: int
    orders_in_transit: int     # processing + shipped + partially_shipped
    orders_delivered: int      # in the window

    # Customer metrics
    active_customers: int      # orgs with ≥1 activity in window

    # Compliance (cross-org)
    compliance_expired_count: int
    compliance_expiring_30_count: int

    # Inventory
    low_stock_accounts: int    # orgs with ≥1 low-stock item

    # Window
    from_date: date | None
    to_date: date | None


class IDSDashboardResponse(BaseModel):
    """Full admin dashboard data payload."""
    kpis: IDSDashboardKPIs
    rfq_pipeline: list[RFQPipelineItem]
    quote_aging: list[QuoteAgingItem]
    # Recent activity: reuse existing list schemas — top 10 from each domain
    # (sent as separate /rfqs, /quotes, /orders paginated calls in client)
