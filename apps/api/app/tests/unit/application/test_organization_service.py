"""
Unit tests — OrganizationService.

Tests business logic with mocked repositories (no DB required).
"""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.organization_service import OrganizationService
from app.core.errors import AlreadyExistsError, BusinessRuleError

pytestmark = [pytest.mark.unit]


def _make_org(**kwargs):
    org = MagicMock()
    org.id = uuid.uuid4()
    org.name = kwargs.get("name", "Sfax Petro")
    org.slug = kwargs.get("slug", "sfax-petro")
    org.tax_id = kwargs.get("tax_id", None)
    org.is_active = kwargs.get("is_active", True)
    org.is_ids_tenant = kwargs.get("is_ids_tenant", False)
    return org


def _make_service(org=None, slug_exists=False, tax_exists=False):
    org_repo = AsyncMock()
    site_repo = AsyncMock()
    audit_repo = AsyncMock()

    org_repo.exists_by_slug.return_value = slug_exists
    org_repo.exists_by_tax_id.return_value = tax_exists
    org_repo.get_by_id.return_value = org or _make_org()
    org_repo.create.return_value = org or _make_org()
    org_repo.save.side_effect = lambda x: x

    return (
        OrganizationService(org_repo, site_repo, audit_repo),
        org_repo,
        site_repo,
        audit_repo,
    )


class TestCreateOrganization:
    async def test_create_success(self):
        service, org_repo, _, audit = _make_service()
        result = await service.create_organization(
            name="Test Org",
            slug="test-org",
            actor_id=uuid.uuid4(),
            actor_role="IDS_ADMIN",
        )
        org_repo.create.assert_called_once()
        audit.log.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "organization_created"

    async def test_duplicate_slug_raises(self):
        service, _, _, _ = _make_service(slug_exists=True)
        with pytest.raises(AlreadyExistsError):
            await service.create_organization(
                name="Test Org",
                slug="existing-slug",
                actor_id=uuid.uuid4(),
                actor_role="IDS_ADMIN",
            )

    async def test_duplicate_tax_id_raises(self):
        service, _, _, _ = _make_service(slug_exists=False, tax_exists=True)
        with pytest.raises(AlreadyExistsError):
            await service.create_organization(
                name="Test Org",
                slug="unique-slug",
                actor_id=uuid.uuid4(),
                actor_role="IDS_ADMIN",
                tax_id="1234567",
            )


class TestDeactivateOrganization:
    async def test_deactivate_normal_org(self):
        org = _make_org(is_active=True, is_ids_tenant=False)
        service, org_repo, _, audit = _make_service(org=org)

        await service.deactivate_organization(
            org_id=org.id, actor_id=uuid.uuid4(), actor_role="IDS_ADMIN"
        )
        assert org.is_active is False
        org_repo.save.assert_called_once()

    async def test_cannot_deactivate_ids_tenant(self):
        org = _make_org(is_ids_tenant=True)
        service, _, _, _ = _make_service(org=org)

        with pytest.raises(BusinessRuleError):
            await service.deactivate_organization(
                org_id=org.id, actor_id=uuid.uuid4(), actor_role="IDS_ADMIN"
            )


class TestSiteCRUD:
    async def test_create_site(self):
        org = _make_org()
        service, _, site_repo, audit = _make_service(org=org)
        site = MagicMock()
        site.id = uuid.uuid4()
        site_repo.create.return_value = site

        await service.create_site(
            org_id=org.id,
            actor_id=uuid.uuid4(),
            actor_role="IDS_ADMIN",
            name="Site A",
        )
        site_repo.create.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "site_created"

    async def test_deactivate_site(self):
        org_id = uuid.uuid4()
        site = MagicMock()
        site.id = uuid.uuid4()
        site.organization_id = org_id
        site.is_active = True

        service, _, site_repo, audit = _make_service()
        site_repo.get_by_id_for_org.return_value = site
        site_repo.save.side_effect = lambda x: x

        await service.deactivate_site(
            org_id=org_id,
            site_id=site.id,
            actor_id=uuid.uuid4(),
            actor_role="IDS_ADMIN",
        )
        assert site.is_active is False
        assert audit.log.call_args.kwargs["action"] == "site_deactivated"
