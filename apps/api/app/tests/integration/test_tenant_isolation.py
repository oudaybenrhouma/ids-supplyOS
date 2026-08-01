"""
Integration tests — Tenant Isolation.

Verifies that a customer user from Organisation A cannot access
records belonging to Organisation B.

CRITICAL: These tests must pass before any feature ships to production.
See docs/SECURITY.md §6.7.

Requires: running PostgreSQL (mark: integration).
"""
from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration]


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires full RFQ API")
async def test_customer_cannot_read_other_org_rfq(api_client, db_session):
    """
    A CUSTOMER_BUYER from Org A must receive 404 (not 200) when requesting
    an RFQ that belongs to Org B.

    TODO (Milestone 3):
      1. Create org_a and org_b via OrganizationRepository
      2. Create a buyer user in org_a
      3. Create an RFQ owned by org_b
      4. Authenticate as org_a buyer
      5. GET /api/v1/rfqs/{rfq_b_id}
      6. Assert HTTP 404 (NOT_FOUND — tenant-scoped away, not 403)
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires full Quote API")
async def test_customer_cannot_read_other_org_quote(api_client, db_session):
    """
    A CUSTOMER_APPROVER from Org A must NOT see a quote belonging to Org B.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 4 — requires full Order API")
async def test_customer_cannot_read_other_org_orders(api_client, db_session):
    """
    A CUSTOMER_BUYER from Org A must NOT see orders belonging to Org B.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 4 — requires Compliance API")
async def test_customer_cannot_read_other_org_compliance(api_client, db_session):
    """
    A CUSTOMER_HSE from Org A must NOT see compliance documents of Org B.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 2 — requires User API")
async def test_ids_user_can_read_any_org_rfq(api_client, db_session):
    """
    An IDS_SALES user must be able to read RFQs from any organisation.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires File API")
async def test_cross_tenant_file_download_blocked(api_client, db_session):
    """
    A customer from Org A must receive 403 when downloading a file
    that belongs to Org B.
    """
    pass
