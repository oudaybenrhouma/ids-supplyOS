"""
Unit tests for the IDS Dashboard schemas.
Tests that schemas serialize correctly and enforce field constraints.
No DB required — pure schema / domain validation.
"""
from __future__ import annotations

from decimal import Decimal
from datetime import date

import pytest

from app.interfaces.schemas.dashboard import (
    IDSDashboardKPIs,
    IDSDashboardResponse,
    QuoteAgingItem,
    RFQPipelineItem,
)


class TestRFQPipelineItem:
    def test_basic_construction(self) -> None:
        item = RFQPipelineItem(status="submitted", count=5, label="Soumis")
        assert item.status == "submitted"
        assert item.count == 5
        assert item.label == "Soumis"

    def test_zero_count_valid(self) -> None:
        item = RFQPipelineItem(status="draft", count=0, label="Brouillon")
        assert item.count == 0


class TestQuoteAgingItem:
    def test_basic_construction(self) -> None:
        item = QuoteAgingItem(
            bucket="0-7d",
            label="< 7 jours",
            count=3,
            total_value=Decimal("15000.00"),
        )
        assert item.bucket == "0-7d"
        assert item.total_value == Decimal("15000.00")

    def test_zero_total_value(self) -> None:
        item = QuoteAgingItem(
            bucket=">60d",
            label="> 60 jours",
            count=0,
            total_value=Decimal("0"),
        )
        assert item.total_value == Decimal("0")


class TestIDSDashboardKPIs:
    def _make_kpis(self, **overrides) -> IDSDashboardKPIs:
        defaults = dict(
            rfqs_submitted_total=42,
            rfqs_unassigned=5,
            rfqs_in_review=8,
            quotes_open=15,
            quotes_pending_approval=3,
            quotes_sent=7,
            quote_conversion_rate=Decimal("67.5"),
            accepted_quote_value=Decimal("125000.00"),
            orders_pending=4,
            orders_in_transit=6,
            orders_delivered=10,
            active_customers=18,
            compliance_expired_count=2,
            compliance_expiring_30_count=4,
            low_stock_accounts=3,
            from_date=None,
            to_date=None,
        )
        defaults.update(overrides)
        return IDSDashboardKPIs(**defaults)

    def test_full_construction(self) -> None:
        kpis = self._make_kpis()
        assert kpis.rfqs_submitted_total == 42
        assert kpis.active_customers == 18
        assert kpis.accepted_quote_value == Decimal("125000.00")

    def test_null_revenue_fields_allowed(self) -> None:
        """Revenue fields can be None when user lacks dashboard:internal."""
        kpis = self._make_kpis(
            accepted_quote_value=None,
            quote_conversion_rate=None,
        )
        assert kpis.accepted_quote_value is None
        assert kpis.quote_conversion_rate is None

    def test_with_date_window(self) -> None:
        kpis = self._make_kpis(
            from_date=date(2026, 1, 1),
            to_date=date(2026, 12, 31),
        )
        assert kpis.from_date == date(2026, 1, 1)
        assert kpis.to_date == date(2026, 12, 31)

    def test_zero_counts_valid(self) -> None:
        """All zero metrics should be valid (empty system)."""
        kpis = self._make_kpis(
            rfqs_submitted_total=0,
            quotes_open=0,
            active_customers=0,
            compliance_expired_count=0,
            low_stock_accounts=0,
        )
        assert kpis.rfqs_submitted_total == 0
        assert kpis.active_customers == 0


class TestIDSDashboardResponse:
    def test_full_response(self) -> None:
        kpis = IDSDashboardKPIs(
            rfqs_submitted_total=10,
            rfqs_unassigned=2,
            rfqs_in_review=3,
            quotes_open=5,
            quotes_pending_approval=1,
            quotes_sent=2,
            quote_conversion_rate=Decimal("50.0"),
            accepted_quote_value=Decimal("50000.00"),
            orders_pending=2,
            orders_in_transit=3,
            orders_delivered=5,
            active_customers=8,
            compliance_expired_count=1,
            compliance_expiring_30_count=2,
            low_stock_accounts=1,
            from_date=None,
            to_date=None,
        )
        pipeline = [
            RFQPipelineItem(status="submitted", count=5, label="Soumis"),
            RFQPipelineItem(status="in_review", count=3, label="En cours"),
        ]
        aging = [
            QuoteAgingItem(bucket="0-7d", label="< 7j", count=3, total_value=Decimal("15000")),
        ]
        response = IDSDashboardResponse(kpis=kpis, rfq_pipeline=pipeline, quote_aging=aging)
        assert response.kpis.rfqs_submitted_total == 10
        assert len(response.rfq_pipeline) == 2
        assert len(response.quote_aging) == 1

    def test_empty_pipeline_and_aging(self) -> None:
        """Empty aggregation lists are valid (no data yet)."""
        kpis = IDSDashboardKPIs(
            rfqs_submitted_total=0,
            rfqs_unassigned=0,
            rfqs_in_review=0,
            quotes_open=0,
            quotes_pending_approval=0,
            quotes_sent=0,
            quote_conversion_rate=None,
            accepted_quote_value=None,
            orders_pending=0,
            orders_in_transit=0,
            orders_delivered=0,
            active_customers=0,
            compliance_expired_count=0,
            compliance_expiring_30_count=0,
            low_stock_accounts=0,
            from_date=None,
            to_date=None,
        )
        response = IDSDashboardResponse(kpis=kpis, rfq_pipeline=[], quote_aging=[])
        assert response.rfq_pipeline == []
        assert response.quote_aging == []

    def test_serialization_to_dict(self) -> None:
        """Verify the response can be serialized (for JSON response)."""
        kpis = IDSDashboardKPIs(
            rfqs_submitted_total=1,
            rfqs_unassigned=0,
            rfqs_in_review=0,
            quotes_open=0,
            quotes_pending_approval=0,
            quotes_sent=0,
            quote_conversion_rate=None,
            accepted_quote_value=None,
            orders_pending=0,
            orders_in_transit=0,
            orders_delivered=0,
            active_customers=0,
            compliance_expired_count=0,
            compliance_expiring_30_count=0,
            low_stock_accounts=0,
            from_date=None,
            to_date=None,
        )
        response = IDSDashboardResponse(kpis=kpis, rfq_pipeline=[], quote_aging=[])
        d = response.model_dump()
        assert "kpis" in d
        assert "rfq_pipeline" in d
        assert "quote_aging" in d
        # Revenue fields present but None for non-internal
        assert d["kpis"]["accepted_quote_value"] is None
