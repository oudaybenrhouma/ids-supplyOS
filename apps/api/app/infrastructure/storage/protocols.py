"""
StorageAdapter protocol — object storage abstraction.
Implementations: s3.py (MinIO + AWS S3 via aioboto3).

Storage key convention:
  {org_or_global}/{entity_type}/{entity_id}/{uuid}_{safe_filename}

Buckets (from Settings):
  storage_bucket_documents  — compliance, general customer docs
  storage_bucket_products   — product datasheets, SDS, manuals
  storage_bucket_compliance — compliance certificates (can be same as documents)
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class StorageAdapter(Protocol):
    """
    Abstraction over S3-compatible object storage (MinIO / AWS S3).
    All file I/O goes through this interface — never via direct boto3 calls
    in application or domain code.
    """

    async def upload(
        self,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Upload bytes to storage. Returns the storage key."""
        ...

    async def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expiry_seconds: int = 900,
        filename: str | None = None,
    ) -> str:
        """Generate a pre-signed download URL (default 15 minutes)."""
        ...

    async def delete(self, bucket: str, key: str) -> None:
        """Remove an object from storage."""
        ...

    async def exists(self, bucket: str, key: str) -> bool:
        """Check whether an object exists."""
        ...

    async def get_object_size(self, bucket: str, key: str) -> int:
        """Return the byte size of an object, or 0 if not found."""
        ...
