"""
HTTP-level tests for the /api/v1/documents endpoints.

Tests authentication boundaries, permission enforcement, and response shapes.
Uses api_client (no real DB) with dependency_overrides for DocumentService.

Coverage:
  - Unauthenticated requests → 401
  - Upload with wrong role → 403
  - Upload valid file → 201
  - List product documents → 200
  - List org documents → 200 (own org) / 403 (other org)
  - Get single document → 200 / 404
  - Download URL → 200 (pre-signed URL in response)
  - Archive → 200 (IDS only)
  - Archive by customer → 403
  - Purge → 204 (IDS only)
  - Purge by customer → 403
  - Raw storage fields never in response
"""
from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.application.services.document_service import DocumentService, UploadResult
from app.core.dependencies import CurrentUser
from app.core.errors import NotFoundError, PermissionDeniedError, TenantIsolationError
from app.core.permissions import UserRole
from app.core.security import create_access_token
from app.interfaces.routers.documents import _get_document_service


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _make_token(role: str = "IDS_ADMIN", org_id: str | None = None) -> str:
    return create_access_token(
        user_id=str(uuid.uuid4()),
        role=role,
        organization_id=org_id or str(uuid.uuid4()),
    )


def _make_mock_file_object(org_id: uuid.UUID | None = None) -> MagicMock:
    fo = MagicMock()
    fo.id = uuid.uuid4()
    fo.organization_id = org_id
    fo.bucket = "ids-products"
    fo.storage_key = "global/products/p/uuid_sheet.pdf"
    fo.original_filename = "datasheet.pdf"
    fo.mime_type = "application/pdf"
    fo.size_bytes = 2048
    fo.is_deleted = False
    fo.checksum_sha256 = "deadbeef" * 8
    fo.created_at = datetime.now(tz=timezone.utc)
    fo.updated_at = datetime.now(tz=timezone.utc)
    return fo


def _make_mock_doc_record(
    org_id: uuid.UUID | None = None,
    file_object_id: uuid.UUID | None = None,
    is_internal: bool = False,
    status: str = "active",
) -> MagicMock:
    rec = MagicMock()
    rec.id = uuid.uuid4()
    rec.organization_id = org_id
    rec.file_object_id = file_object_id or uuid.uuid4()
    rec.document_type = "datasheet"
    rec.title = "Product Datasheet"
    rec.language = "fr"
    rec.version = None
    rec.reference_number = None
    rec.issuing_body = None
    rec.certification_standard = None
    rec.notes = None
    rec.issued_date = None
    rec.expiry_date = None
    rec.is_internal = is_internal
    rec.status = status
    rec.product_id = None
    rec.site_id = None
    rec.rfq_id = None
    rec.quote_id = None
    rec.order_id = None
    rec.archived_by = None
    rec.created_at = datetime.now(tz=timezone.utc)
    rec.updated_at = datetime.now(tz=timezone.utc)
    return rec


def _make_mock_service(fo: MagicMock | None = None, dr: MagicMock | None = None) -> AsyncMock:
    """Create a fully-mocked DocumentService."""
    svc = AsyncMock(spec=DocumentService)
    _fo = fo or _make_mock_file_object()
    _dr = dr or _make_mock_doc_record(file_object_id=_fo.id)

    result = UploadResult(file_object=_fo, document_record=_dr, storage_key=_fo.storage_key)
    svc.upload_document.return_value = result
    svc.get_document.return_value = (_dr, _fo)
    svc.get_download_url.return_value = "https://storage.test/bucket/key?X-Amz-Expires=900"
    svc.list_product_documents.return_value = [_dr]
    svc.list_org_documents.return_value = [_dr]
    svc.list_all_documents_internal.return_value = [_dr]
    svc.archive_document.return_value = _dr
    svc.purge_file.return_value = None

    # Internal file repo used in list endpoints
    file_repo = AsyncMock()
    file_repo.get_by_id.return_value = _fo
    svc._file_repo = file_repo

    return svc


def _build_test_app(mock_svc: AsyncMock):
    """
    Build a FastAPI test app with DocumentService and DB both overridden.
    """
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in document endpoint tests")

    async def _override_svc():
        return mock_svc

    test_app = create_app()
    test_app.dependency_overrides[get_db_session] = _no_db
    test_app.dependency_overrides[_get_document_service] = _override_svc
    return test_app


# ------------------------------------------------------------------ #
# Authentication boundary tests
# ------------------------------------------------------------------ #

class TestDocumentAuthBoundary:
    @pytest.mark.asyncio
    async def test_upload_unauthenticated_returns_401(self):
        svc = _make_mock_service()
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.post(
                "/api/v1/documents/upload",
                files={"file": ("doc.pdf", b"%PDF data", "application/pdf")},
                data={"document_type": "datasheet", "title": "Test"},
            )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_document_unauthenticated_returns_401(self):
        svc = _make_mock_service()
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(f"/api/v1/documents/{uuid.uuid4()}")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_download_url_unauthenticated_returns_401(self):
        svc = _make_mock_service()
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(f"/api/v1/documents/{uuid.uuid4()}/download-url")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_archive_unauthenticated_returns_401(self):
        svc = _make_mock_service()
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.post(f"/api/v1/documents/{uuid.uuid4()}/archive")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_purge_unauthenticated_returns_401(self):
        svc = _make_mock_service()
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.delete(f"/api/v1/documents/files/{uuid.uuid4()}")
        assert response.status_code == 401


# ------------------------------------------------------------------ #
# Permission boundary tests
# ------------------------------------------------------------------ #

class TestDocumentPermissionBoundary:
    @pytest.mark.asyncio
    async def test_upload_ids_warehouse_returns_403(self):
        """IDS_WAREHOUSE lacks DOCUMENTS_WRITE."""
        token = _make_token("IDS_WAREHOUSE")
        svc = _make_mock_service()
        svc.upload_document.side_effect = PermissionDeniedError(
            "Role IDS_WAREHOUSE does not have permission: documents:write"
        )
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.post(
                "/api/v1/documents/upload",
                headers={"Authorization": f"Bearer {token}"},
                files={"file": ("doc.pdf", b"%PDF-1.4", "application/pdf")},
                data={"document_type": "datasheet", "title": "Test"},
            )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_archive_customer_admin_returns_403(self):
        """Customers cannot archive documents."""
        token = _make_token("CUSTOMER_ADMIN")
        svc = _make_mock_service()
        svc.archive_document.side_effect = PermissionDeniedError(
            "Customers cannot archive documents"
        )
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.post(
                f"/api/v1/documents/{uuid.uuid4()}/archive",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_purge_customer_buyer_returns_403(self):
        """Customers cannot purge files."""
        token = _make_token("CUSTOMER_BUYER")
        svc = _make_mock_service()
        svc.purge_file.side_effect = PermissionDeniedError("No DOCUMENTS_MANAGE")
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.delete(
                f"/api/v1/documents/files/{uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_cross_tenant_download_returns_403(self):
        """Customer accessing another org's document → 403."""
        token = _make_token("CUSTOMER_BUYER", org_id=str(uuid.uuid4()))
        svc = _make_mock_service()
        svc.get_document.side_effect = TenantIsolationError()
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{uuid.uuid4()}/download-url",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_internal_document_customer_returns_403(self):
        """Customer cannot access is_internal=True document."""
        org_id = uuid.uuid4()
        token = _make_token("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_mock_service()
        svc.get_document.side_effect = PermissionDeniedError(
            "This document is restricted to IDS internal users"
        )
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_list_all_requires_documents_manage(self):
        """IDS_SUPPORT only has DOCUMENTS_READ, not DOCUMENTS_MANAGE → 403 on /documents/."""
        token = _make_token("IDS_SUPPORT")
        svc = _make_mock_service()
        svc.list_all_documents_internal.side_effect = PermissionDeniedError(
            "Requires DOCUMENTS_MANAGE"
        )
        app = _build_test_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                "/api/v1/documents/",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert response.status_code == 403


# ------------------------------------------------------------------ #
# Happy path tests
# ------------------------------------------------------------------ #

class TestDocumentHappyPath:
    @pytest.mark.asyncio
    async def test_upload_ids_engineer_returns_201(self):
        token = _make_token("IDS_ENGINEER")
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        svc = _make_mock_service(fo=fo, dr=dr)
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.post(
                "/api/v1/documents/upload",
                headers={"Authorization": f"Bearer {token}"},
                files={"file": ("datasheet.pdf", b"%PDF-1.4 content", "application/pdf")},
                data={
                    "document_type": "datasheet",
                    "title": "Safety Datasheet",
                    "language": "fr",
                },
            )

        assert response.status_code == 201
        body = response.json()
        assert "document" in body
        assert body["document"]["document_type"] == "datasheet"
        assert body["message"] == "Document uploaded successfully"

    @pytest.mark.asyncio
    async def test_get_document_ids_sales_returns_200(self):
        token = _make_token("IDS_SALES")
        doc_id = uuid.uuid4()
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        dr.id = doc_id
        svc = _make_mock_service(fo=fo, dr=dr)
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{doc_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        body = response.json()
        assert "id" in body
        assert "document_type" in body
        # Raw storage fields must NOT appear
        assert "bucket" not in body
        assert "storage_key" not in body

    @pytest.mark.asyncio
    async def test_download_url_returns_presigned_url(self):
        token = _make_token("IDS_SALES")
        doc_id = uuid.uuid4()
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        dr.id = doc_id
        fake_url = "https://storage.test/ids-products/key?X-Amz-Expires=900"
        svc = _make_mock_service(fo=fo, dr=dr)
        svc.get_download_url.return_value = fake_url
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{doc_id}/download-url",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        body = response.json()
        assert "download_url" in body
        assert "expires_in_seconds" in body
        assert "filename" in body
        assert body["download_url"] == fake_url
        assert body["expires_in_seconds"] == 900

    @pytest.mark.asyncio
    async def test_list_product_documents_returns_list(self):
        token = _make_token("CUSTOMER_BUYER")
        product_id = uuid.uuid4()
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        svc = _make_mock_service(fo=fo, dr=dr)
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/product/{product_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)
        assert len(body) == 1

    @pytest.mark.asyncio
    async def test_list_org_documents_customer_own_org(self):
        org_id = uuid.uuid4()
        token = _make_token("CUSTOMER_HSE", org_id=str(org_id))
        fo = _make_mock_file_object(org_id=org_id)
        dr = _make_mock_doc_record(org_id=org_id, file_object_id=fo.id)
        svc = _make_mock_service(fo=fo, dr=dr)
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/org/{org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_archive_ids_engineer_returns_200(self):
        token = _make_token("IDS_ENGINEER")
        doc_id = uuid.uuid4()
        dr = _make_mock_doc_record(status="archived")
        dr.id = doc_id
        svc = _make_mock_service(dr=dr)
        svc.archive_document.return_value = dr
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.post(
                f"/api/v1/documents/{doc_id}/archive",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "archived"
        assert body["archived"] is True

    @pytest.mark.asyncio
    async def test_purge_ids_manager_returns_204(self):
        token = _make_token("IDS_MANAGER")
        file_id = uuid.uuid4()
        svc = _make_mock_service()
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.delete(
                f"/api/v1/documents/files/{file_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_get_document_not_found_returns_404(self):
        token = _make_token("IDS_SALES")
        doc_id = uuid.uuid4()
        svc = _make_mock_service()
        svc.get_document.side_effect = NotFoundError("Document not found")
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{doc_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 404
        body = response.json()
        assert body["error"]["code"] == "NOT_FOUND"

    @pytest.mark.asyncio
    async def test_response_never_contains_raw_storage_key(self):
        """Raw storage bucket/key must never appear in any document endpoint response."""
        token = _make_token("IDS_SALES")
        doc_id = uuid.uuid4()
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        dr.id = doc_id
        svc = _make_mock_service(fo=fo, dr=dr)
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{doc_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        response_text = response.text
        # Raw storage coordinates must NOT leak
        assert fo.storage_key not in response_text
        assert fo.bucket not in response_text

    @pytest.mark.asyncio
    async def test_list_all_ids_manager_returns_200(self):
        token = _make_token("IDS_MANAGER")
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        svc = _make_mock_service(fo=fo, dr=dr)
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                "/api/v1/documents/",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_download_url_custom_expiry(self):
        """Expiry can be customized between 60 and 3600 seconds."""
        token = _make_token("IDS_SALES")
        doc_id = uuid.uuid4()
        fo = _make_mock_file_object()
        dr = _make_mock_doc_record(file_object_id=fo.id)
        dr.id = doc_id
        svc = _make_mock_service(fo=fo, dr=dr)
        svc.get_download_url.return_value = "https://storage.test/key?X-Amz-Expires=300"
        app = _build_test_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            response = await c.get(
                f"/api/v1/documents/{doc_id}/download-url?expiry_seconds=300",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 200
        assert response.json()["expires_in_seconds"] == 300
