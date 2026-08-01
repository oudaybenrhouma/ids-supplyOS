"""
Integration tests — Quote Internal Data Protection.

Verifies that cost price, margin, and internal notes fields
are NEVER returned to customer-facing API responses.

CRITICAL: These tests must pass before any quote feature ships.
See docs/SECURITY.md §5.4, docs/API.md §10.

Requires: running PostgreSQL (mark: integration).
"""
from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration]

# Fields that must NEVER appear in customer-facing quote responses
FORBIDDEN_CUSTOMER_FIELDS = {
    "total_cost",
    "gross_margin",
    "unit_cost",
    "line_margin",
    "internal_notes",
}


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires full Quote API")
async def test_customer_approver_cannot_see_quote_cost_fields(
    api_client, db_session
):
    """
    GET /api/v1/quotes/{id} called as CUSTOMER_APPROVER must NOT return
    total_cost, gross_margin, unit_cost, line_margin, or internal_notes.

    TODO (Milestone 3):
      1. Create org + customer approver user
      2. Create IDS quote with cost fields set
      3. Authenticate as customer approver
      4. GET /api/v1/quotes/{id}
      5. Assert response JSON contains none of FORBIDDEN_CUSTOMER_FIELDS
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires full Quote API")
async def test_ids_sales_can_see_quote_cost_fields(api_client, db_session):
    """
    GET /api/v1/quotes/{id} called as IDS_SALES must return
    total_cost, gross_margin, unit_cost, line_margin (requires quote:read:internal).
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires full Quote API")
async def test_quote_list_customer_view_excludes_margin(api_client, db_session):
    """
    GET /api/v1/quotes called as CUSTOMER_BUYER must not include
    gross_margin or total_cost in any list item.
    """
    pass
