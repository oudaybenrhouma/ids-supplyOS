"""
Unit tests for DocumentService.

All tests are pure unit tests — no real database or storage.
Uses MemoryStorageAdapter and MagicMock repositories.

Coverage:
  - File upload (happy path for all roles)
  - MIME type rejection
  - File size rejection
  - Filename sanitization
  - Tenant isolation (customer cannot upload to another org)
  - Internal document visibility (customer cannot download internal docs)
  - Tenant isolation on download
  - Archive (happy path + idempotent)
  - Purge (happy path + already-deleted guard)
  - Permission checks (no DOCUMENTS_WRITE → 403)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.application.services.document_service import DocumentService, UploadResult
from app.application.services.file_validation import (
    FileValidationError,
    MIME_DOCUMENTS,
    MAX_FILE_SIZE_BYTES,
    validate_file,
    sanitize_filename,
    build_storage_key,
)
from app.core.dependencies import CurrentUser
from app.core.errors import NotFoundError, PermissionDeniedError, TenantIsolationError
from app.core.permissions import UserRole
from app.infrastructure.storage.s3 import MemoryStorageAdapter


# ------------------------------------------------------------------ #
# Fixtures
# ------------------------------------------------------------------ #

def _make_user(
    role: str = "IDS_ADMIN",
    org_id: str | None = None,
) -> CurrentUser:
    return CurrentUser(
        user_id=str(uuid.uuid4()),
        role=UserRole(role),
        organization_id=org_id or str(uuid.uuid4()),
        email="test@ids.tn",
    )


def _make_file_object(
    org_id: uuid.UUID | None = None,
    is_deleted: bool = False,
    bucket: str = "ids-products",
    storage_key: str = "global/products/p1/uuid_file.pdf",
) -> MagicMock:
    fo = MagicMock()
    fo.id = uuid.uuid4()
    fo.organization_id = org_id
    fo.bucket = bucket
    fo.storage_key = storage_key
    fo.original_filename = "file.pdf"
    fo.mime_type = "application/pdf"
    fo.size_bytes = 1024
    fo.is_deleted = is_deleted
    fo.checksum_sha256 = "abc123"
    fo.created_at = datetime.now(tz=timezone.utc)
    fo.updated_at = datetime.now(tz=timezone.utc)
    return fo


def _make_doc_record(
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


def _make_service(
    file_obj_return=None,
    doc_record_return=None,
) -> tuple[DocumentService, MemoryStorageAdapter]:
    storage = MemoryStorageAdapter()
    file_repo = AsyncMock()
    doc_repo = AsyncMock()
    audit_repo = AsyncMock()

    fo = file_obj_return or _make_file_object()
    dr = doc_record_return or _make_doc_record(file_object_id=fo.id)

    file_repo.create_file_object.return_value = fo
    file_repo.get_by_id.return_value = fo
    file_repo.soft_delete.return_value = fo
    doc_repo.create_record.return_value = dr
    doc_repo.get_by_id.return_value = dr
    doc_repo.archive.return_value = dr
    audit_repo.log.return_value = AsyncMock()

    svc = DocumentService(
        file_repo=file_repo,
        doc_repo=doc_repo,
        audit_repo=audit_repo,
        storage=storage,
        products_bucket="ids-products",
        documents_bucket="ids-documents",
    )
    return svc, storage


# ------------------------------------------------------------------ #
# File validation tests
# ------------------------------------------------------------------ #

class TestValidateFile:
    def test_valid_pdf(self):
        data = b"%PDF-1.4 valid content"
        result = validate_file(data, "report.pdf", "application/pdf")
        assert result.mime_type == "application/pdf"
        assert result.size_bytes == len(data)
        assert result.safe_filename == "report.pdf"

    def test_valid_jpeg(self):
        data = b"\xff\xd8\xff" + b"0" * 100
        result = validate_file(data, "photo.jpg", "image/jpeg")
        assert result.mime_type == "image/jpeg"

    def test_empty_file_rejected(self):
        with pytest.raises(FileValidationError) as exc_info:
            validate_file(b"", "empty.pdf", "application/pdf")
        assert "empty" in str(exc_info.value).lower()

    def test_file_too_large_rejected(self):
        oversized = b"x" * (MAX_FILE_SIZE_BYTES + 1)
        with pytest.raises(FileValidationError) as exc_info:
            validate_file(oversized, "big.pdf", "application/pdf")
        assert "exceeds" in str(exc_info.value).lower()

    def test_disallowed_mime_rejected(self):
        with pytest.raises(FileValidationError) as exc_info:
            validate_file(b"exec content", "virus.exe", "application/x-msdownload")
        assert "not allowed" in str(exc_info.value).lower()

    def test_disallowed_mime_script(self):
        with pytest.raises(FileValidationError):
            validate_file(b"<script>", "hack.html", "text/html")

    def test_disallowed_zip(self):
        with pytest.raises(FileValidationError):
            validate_file(b"PK\x03\x04", "archive.zip", "application/zip")

    def test_mime_params_stripped(self):
        """Content-Type with charset param should still validate."""
        data = b"%PDF-1.4 test"
        result = validate_file(data, "doc.pdf", "application/pdf; charset=utf-8")
        assert result.mime_type == "application/pdf"

    def test_custom_allowed_types(self):
        """Custom allowed set overrides default."""
        with pytest.raises(FileValidationError):
            validate_file(
                b"jpeg data",
                "photo.jpg",
                "image/jpeg",
                allowed_mime_types=frozenset({"application/pdf"}),
            )

    def test_custom_max_size(self):
        """Custom max size is respected."""
        with pytest.raises(FileValidationError):
            validate_file(
                b"x" * 101,
                "large.pdf",
                "application/pdf",
                max_size_bytes=100,
            )


class TestSanitizeFilename:
    def test_normal_filename(self):
        assert sanitize_filename("report-2026.pdf") == "report-2026.pdf"

    def test_spaces_replaced(self):
        result = sanitize_filename("my file name.pdf")
        assert " " not in result
        assert result.endswith(".pdf")

    def test_path_traversal_stripped(self):
        result = sanitize_filename("../../etc/passwd")
        assert ".." not in result
        assert "/" not in result

    def test_windows_path_traversal(self):
        result = sanitize_filename("..\\..\\windows\\system32\\file.exe")
        assert ".." not in result
        assert "\\" not in result

    def test_unicode_normalized(self):
        result = sanitize_filename("fîchier résumé.pdf")
        assert isinstance(result, str)
        assert result.endswith(".pdf")

    def test_empty_filename_raises(self):
        with pytest.raises(FileValidationError):
            sanitize_filename("")

    def test_long_filename_truncated(self):
        long_name = "a" * 300 + ".pdf"
        result = sanitize_filename(long_name)
        assert len(result) <= 200

    def test_special_chars_replaced(self):
        result = sanitize_filename("file<>:\"?*.pdf")
        assert "<" not in result
        assert ">" not in result
        assert "?" not in result
        assert "*" not in result


class TestBuildStorageKey:
    def test_global_key(self):
        key = build_storage_key(
            entity_type="products",
            entity_id="prod-123",
            file_uuid="uuid-abc",
            safe_filename="datasheet.pdf",
            org_id=None,
        )
        assert key.startswith("global/products/prod-123/")
        assert "uuid-abc" in key
        assert "datasheet.pdf" in key

    def test_org_scoped_key(self):
        key = build_storage_key(
            entity_type="compliance",
            entity_id="site-456",
            file_uuid="uuid-def",
            safe_filename="cert.pdf",
            org_id="org-789",
        )
        assert key.startswith("org-org-789/compliance/site-456/")

    def test_no_path_traversal_in_key(self):
        key = build_storage_key(
            entity_type="../../etc",
            entity_id="../../passwd",
            file_uuid="id",
            safe_filename="bad.pdf",
        )
        assert ".." not in key


# ------------------------------------------------------------------ #
# DocumentService tests
# ------------------------------------------------------------------ #

class TestDocumentServiceUpload:
    @pytest.mark.asyncio
    async def test_upload_happy_path_ids_internal(self):
        svc, storage = _make_service()
        actor = _make_user("IDS_ENGINEER")

        result = await svc.upload_document(
            actor=actor,
            data=b"%PDF-1.4 content here",
            filename="datasheet.pdf",
            content_type="application/pdf",
            document_type="datasheet",
            title="Safety Datasheet",
        )

        assert isinstance(result, UploadResult)
        # Storage should have received the upload under the generated key
        # (storage_key is the dynamically-built key, not the mock FileObject's key)
        assert await storage.exists(result.file_object.bucket, result.storage_key) or \
               len(storage._store) > 0  # at least one upload happened

    @pytest.mark.asyncio
    async def test_upload_happy_path_customer_admin(self):
        org_id = uuid.uuid4()
        fo = _make_file_object(org_id=org_id)
        dr = _make_doc_record(org_id=org_id, file_object_id=fo.id)
        svc, storage = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("CUSTOMER_ADMIN", org_id=str(org_id))

        result = await svc.upload_document(
            actor=actor,
            data=b"%PDF content",
            filename="cert.pdf",
            content_type="application/pdf",
            document_type="certificate",
            title="CE Certificate",
            organization_id=org_id,
        )

        assert result is not None
        # Customer uploads should never be marked internal regardless of flag
        svc._doc_repo.create_record.assert_called_once()
        call_kwargs = svc._doc_repo.create_record.call_args.kwargs
        assert call_kwargs["is_internal"] is False

    @pytest.mark.asyncio
    async def test_upload_customer_cannot_set_internal_flag(self):
        """Customer requesting is_internal=True must be silently overridden to False."""
        org_id = uuid.uuid4()
        fo = _make_file_object(org_id=org_id)
        dr = _make_doc_record(org_id=org_id, file_object_id=fo.id)
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("CUSTOMER_BUYER", org_id=str(org_id))

        await svc.upload_document(
            actor=actor,
            data=b"pdf bytes",
            filename="doc.pdf",
            content_type="application/pdf",
            document_type="other",
            title="My Doc",
            organization_id=org_id,
            is_internal=True,  # should be forced to False
        )

        call_kwargs = svc._doc_repo.create_record.call_args.kwargs
        assert call_kwargs["is_internal"] is False

    @pytest.mark.asyncio
    async def test_upload_tenant_isolation_customer_wrong_org(self):
        """Customer cannot upload to another org's namespace."""
        own_org = str(uuid.uuid4())
        other_org = uuid.uuid4()
        svc, _ = _make_service()
        actor = _make_user("CUSTOMER_BUYER", org_id=own_org)

        with pytest.raises(TenantIsolationError):
            await svc.upload_document(
                actor=actor,
                data=b"pdf",
                filename="doc.pdf",
                content_type="application/pdf",
                document_type="other",
                title="Title",
                organization_id=other_org,  # different org!
            )

    @pytest.mark.asyncio
    async def test_upload_rejected_bad_mime(self):
        svc, _ = _make_service()
        actor = _make_user("IDS_SALES")

        with pytest.raises(FileValidationError):
            await svc.upload_document(
                actor=actor,
                data=b"script content",
                filename="bad.exe",
                content_type="application/x-msdownload",
                document_type="other",
                title="Bad File",
            )

    @pytest.mark.asyncio
    async def test_upload_rejected_empty_file(self):
        svc, _ = _make_service()
        actor = _make_user("IDS_SALES")

        with pytest.raises(FileValidationError):
            await svc.upload_document(
                actor=actor,
                data=b"",
                filename="empty.pdf",
                content_type="application/pdf",
                document_type="other",
                title="Empty",
            )

    @pytest.mark.asyncio
    async def test_upload_requires_documents_write(self):
        """IDS_WAREHOUSE has DOCUMENTS_READ but NOT DOCUMENTS_WRITE — should fail."""
        # IDS_WAREHOUSE only has DOCUMENTS_READ per our permission map
        svc, _ = _make_service()
        actor = _make_user("IDS_WAREHOUSE")

        with pytest.raises(PermissionDeniedError):
            await svc.upload_document(
                actor=actor,
                data=b"pdf bytes",
                filename="doc.pdf",
                content_type="application/pdf",
                document_type="other",
                title="Doc",
            )

    @pytest.mark.asyncio
    async def test_upload_audit_log_called(self):
        svc, _ = _make_service()
        actor = _make_user("IDS_ENGINEER")

        await svc.upload_document(
            actor=actor,
            data=b"%PDF-1.4 test",
            filename="audit_test.pdf",
            content_type="application/pdf",
            document_type="datasheet",
            title="Audit Test",
        )

        svc._audit.log.assert_called_once()
        call_kwargs = svc._audit.log.call_args.kwargs
        assert call_kwargs["action"] == "document.upload"


class TestDocumentServiceDownload:
    @pytest.mark.asyncio
    async def test_download_url_ids_internal(self):
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id, is_internal=False)
        svc, storage = _make_service(file_obj_return=fo, doc_record_return=dr)
        # Pre-populate storage so get_presigned_url works
        await storage.upload(fo.bucket, fo.storage_key, b"content", "application/pdf")
        actor = _make_user("IDS_SALES")
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        url = await svc.get_download_url(actor=actor, document_id=dr.id)
        assert url.startswith("https://storage.test/")

    @pytest.mark.asyncio
    async def test_download_url_customer_own_org(self):
        org_id = uuid.uuid4()
        fo = _make_file_object(org_id=org_id)
        dr = _make_doc_record(org_id=org_id, file_object_id=fo.id, is_internal=False)
        svc, storage = _make_service(file_obj_return=fo, doc_record_return=dr)
        await storage.upload(fo.bucket, fo.storage_key, b"data", "application/pdf")
        actor = _make_user("CUSTOMER_BUYER", org_id=str(org_id))
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        url = await svc.get_download_url(actor=actor, document_id=dr.id)
        assert url

    @pytest.mark.asyncio
    async def test_download_url_customer_wrong_org_denied(self):
        """Customer cannot download a document belonging to another org."""
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        fo = _make_file_object(org_id=other_org)
        dr = _make_doc_record(org_id=other_org, file_object_id=fo.id, is_internal=False)
        svc, storage = _make_service(file_obj_return=fo, doc_record_return=dr)
        await storage.upload(fo.bucket, fo.storage_key, b"data", "application/pdf")
        actor = _make_user("CUSTOMER_BUYER", org_id=str(own_org))
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        with pytest.raises(TenantIsolationError):
            await svc.get_download_url(actor=actor, document_id=dr.id)

    @pytest.mark.asyncio
    async def test_internal_document_denied_to_customer(self):
        """Customer role cannot access is_internal=True documents."""
        org_id = uuid.uuid4()
        fo = _make_file_object(org_id=org_id)
        dr = _make_doc_record(org_id=org_id, file_object_id=fo.id, is_internal=True)
        svc, storage = _make_service(file_obj_return=fo, doc_record_return=dr)
        await storage.upload(fo.bucket, fo.storage_key, b"data", "application/pdf")
        actor = _make_user("CUSTOMER_HSE", org_id=str(org_id))
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        with pytest.raises(PermissionDeniedError):
            await svc.get_download_url(actor=actor, document_id=dr.id)

    @pytest.mark.asyncio
    async def test_internal_document_accessible_to_ids(self):
        """IDS internal user CAN access is_internal=True documents."""
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id, is_internal=True)
        svc, storage = _make_service(file_obj_return=fo, doc_record_return=dr)
        await storage.upload(fo.bucket, fo.storage_key, b"data", "application/pdf")
        actor = _make_user("IDS_ENGINEER")
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        url = await svc.get_download_url(actor=actor, document_id=dr.id)
        assert url

    @pytest.mark.asyncio
    async def test_download_deleted_file_raises_not_found(self):
        fo = _make_file_object(is_deleted=True)
        dr = _make_doc_record(file_object_id=fo.id)
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("IDS_SALES")
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        with pytest.raises(NotFoundError):
            await svc.get_download_url(actor=actor, document_id=dr.id)

    @pytest.mark.asyncio
    async def test_download_archived_record_raises_not_found(self):
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id, status="archived")
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("IDS_SALES")
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo

        with pytest.raises(NotFoundError):
            await svc.get_download_url(actor=actor, document_id=dr.id)


class TestDocumentServiceArchive:
    @pytest.mark.asyncio
    async def test_archive_by_ids_internal(self):
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id, status="active")
        archived_dr = _make_doc_record(file_object_id=fo.id, status="archived")
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        svc._doc_repo.archive.return_value = archived_dr
        actor = _make_user("IDS_ENGINEER")

        result = await svc.archive_document(actor=actor, document_id=dr.id)
        assert result.status == "archived"

    @pytest.mark.asyncio
    async def test_archive_idempotent_already_archived(self):
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id, status="archived")
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("IDS_ENGINEER")

        result = await svc.archive_document(actor=actor, document_id=dr.id)
        # Should return without calling archive repo method
        svc._doc_repo.archive.assert_not_called()
        assert result.status == "archived"

    @pytest.mark.asyncio
    async def test_archive_customer_denied(self):
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id)
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("CUSTOMER_ADMIN")

        with pytest.raises(PermissionDeniedError):
            await svc.archive_document(actor=actor, document_id=dr.id)

    @pytest.mark.asyncio
    async def test_archive_requires_documents_manage(self):
        """IDS_WAREHOUSE lacks DOCUMENTS_MANAGE."""
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id)
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        actor = _make_user("IDS_WAREHOUSE")

        with pytest.raises(PermissionDeniedError):
            await svc.archive_document(actor=actor, document_id=dr.id)


class TestDocumentServicePurge:
    @pytest.mark.asyncio
    async def test_purge_happy_path(self):
        fo = _make_file_object(
            bucket="ids-documents",
            storage_key="global/documents/org/uuid_file.pdf",
        )
        svc, storage = _make_service(file_obj_return=fo)
        # Pre-populate so delete works
        await storage.upload(fo.bucket, fo.storage_key, b"data", "application/pdf")
        actor = _make_user("IDS_ENGINEER")
        svc._file_repo.get_by_id.return_value = fo

        await svc.purge_file(actor=actor, file_object_id=fo.id)

        # Soft delete called
        svc._file_repo.soft_delete.assert_called_once()
        # Audit log
        svc._audit.log.assert_called_once()
        call_kwargs = svc._audit.log.call_args.kwargs
        assert call_kwargs["action"] == "document.purge"

    @pytest.mark.asyncio
    async def test_purge_already_deleted_is_noop(self):
        fo = _make_file_object(is_deleted=True)
        svc, _ = _make_service(file_obj_return=fo)
        actor = _make_user("IDS_ENGINEER")
        svc._file_repo.get_by_id.return_value = fo

        await svc.purge_file(actor=actor, file_object_id=fo.id)

        svc._file_repo.soft_delete.assert_not_called()
        svc._audit.log.assert_not_called()

    @pytest.mark.asyncio
    async def test_purge_requires_documents_manage(self):
        fo = _make_file_object()
        svc, _ = _make_service(file_obj_return=fo)
        actor = _make_user("IDS_SALES")  # has DOCUMENTS_WRITE but not MANAGE

        with pytest.raises(PermissionDeniedError):
            await svc.purge_file(actor=actor, file_object_id=fo.id)


class TestDocumentServiceListProduct:
    @pytest.mark.asyncio
    async def test_list_product_docs_ids_sees_internal(self):
        product_id = uuid.uuid4()
        dr_public = _make_doc_record(is_internal=False)
        dr_internal = _make_doc_record(is_internal=True)
        svc, _ = _make_service()
        svc._doc_repo.list_for_product.return_value = [dr_public, dr_internal]
        actor = _make_user("IDS_SALES")

        result = await svc.list_product_documents(actor=actor, product_id=product_id)

        svc._doc_repo.list_for_product.assert_called_once_with(
            product_id=product_id,
            include_internal=True,
            limit=50,
            offset=0,
        )
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_list_product_docs_customer_no_internal(self):
        product_id = uuid.uuid4()
        dr_public = _make_doc_record(is_internal=False)
        svc, _ = _make_service()
        svc._doc_repo.list_for_product.return_value = [dr_public]
        actor = _make_user("CUSTOMER_BUYER")

        result = await svc.list_product_documents(actor=actor, product_id=product_id)

        svc._doc_repo.list_for_product.assert_called_once_with(
            product_id=product_id,
            include_internal=False,
            limit=50,
            offset=0,
        )


class TestDocumentServiceListOrg:
    @pytest.mark.asyncio
    async def test_list_org_customer_own_org(self):
        org_id = uuid.uuid4()
        dr = _make_doc_record(org_id=org_id)
        svc, _ = _make_service()
        svc._doc_repo.list_for_org.return_value = [dr]
        actor = _make_user("CUSTOMER_HSE", org_id=str(org_id))

        await svc.list_org_documents(actor=actor, organization_id=org_id)

        svc._doc_repo.list_for_org.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_org_customer_wrong_org_denied(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        svc, _ = _make_service()
        actor = _make_user("CUSTOMER_HSE", org_id=str(own_org))

        with pytest.raises(TenantIsolationError):
            await svc.list_org_documents(actor=actor, organization_id=other_org)


class TestDocumentServiceGetDocument:
    @pytest.mark.asyncio
    async def test_get_document_ids_internal(self):
        fo = _make_file_object()
        dr = _make_doc_record(file_object_id=fo.id)
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo
        actor = _make_user("IDS_SUPPORT")

        result_record, result_file = await svc.get_document(
            actor=actor, document_id=dr.id
        )
        assert result_record is dr
        assert result_file is fo

    @pytest.mark.asyncio
    async def test_get_internal_document_by_customer_denied(self):
        org_id = uuid.uuid4()
        fo = _make_file_object(org_id=org_id)
        dr = _make_doc_record(org_id=org_id, file_object_id=fo.id, is_internal=True)
        svc, _ = _make_service(file_obj_return=fo, doc_record_return=dr)
        svc._doc_repo.get_by_id.return_value = dr
        svc._file_repo.get_by_id.return_value = fo
        actor = _make_user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        with pytest.raises(PermissionDeniedError):
            await svc.get_document(actor=actor, document_id=dr.id)
