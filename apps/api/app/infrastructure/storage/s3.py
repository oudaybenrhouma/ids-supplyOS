"""
S3/MinIO storage adapter — production implementation via aioboto3.

Wraps aioboto3 async operations for object storage.
Used for: product documents, RFQ attachments, compliance files, exports.

Storage key convention:
  {organization_id_or_global}/{entity_type}/{entity_id}/{uuid}_{safe_filename}

Example keys:
  global/products/abc123/3f8a-datasheet-en.pdf
  org-456/compliance/site-789/cert-ce-2026.pdf
  org-456/rfq/rfq-001/photo-valve.jpg
"""
from __future__ import annotations

import structlog

log = structlog.get_logger(__name__)


class S3StorageAdapter:
    """
    Production storage adapter using aioboto3 + MinIO/S3.

    Instantiate once at application startup and inject via dependency.
    The session is created per-operation (aioboto3 is not thread-safe across
    coroutines if you share a single client).
    """

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        region: str = "us-east-1",
        use_ssl: bool = False,
    ) -> None:
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region
        self.use_ssl = use_ssl
        self._client_kwargs: dict = {
            "endpoint_url": endpoint,
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
            "region_name": region,
            "use_ssl": use_ssl,
        }
        log.info(
            "storage_adapter_initialised",
            endpoint=endpoint,
            ssl=use_ssl,
        )

    def _get_session(self):  # type: ignore[return]
        """Return a fresh aioboto3 session per call (thread-safe)."""
        try:
            import aioboto3  # type: ignore[import-not-found]
            return aioboto3.Session()
        except ImportError as exc:
            raise RuntimeError(
                "aioboto3 is required for S3StorageAdapter. "
                "Install it with: pip install aioboto3"
            ) from exc

    async def upload(
        self,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Upload bytes to storage. Returns the storage key."""
        session = self._get_session()
        extra: dict = {"ContentType": content_type}
        if metadata:
            extra["Metadata"] = metadata

        async with session.client("s3", **self._client_kwargs) as s3:
            await s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=data,
                **extra,
            )

        log.info(
            "storage_upload_success",
            bucket=bucket,
            key=key,
            size_bytes=len(data),
            content_type=content_type,
        )
        return key

    async def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expiry_seconds: int = 900,
        filename: str | None = None,
    ) -> str:
        """
        Generate a pre-signed GET URL valid for `expiry_seconds`.
        If `filename` is supplied it is embedded in the Content-Disposition
        header so browsers prompt a download with the original name.
        """
        session = self._get_session()
        params: dict = {"Bucket": bucket, "Key": key}
        if filename:
            params["ResponseContentDisposition"] = (
                f'attachment; filename="{filename}"'
            )

        async with session.client("s3", **self._client_kwargs) as s3:
            url: str = await s3.generate_presigned_url(
                "get_object",
                Params=params,
                ExpiresIn=expiry_seconds,
            )

        log.debug(
            "storage_presigned_url_generated",
            bucket=bucket,
            key=key,
            expiry_seconds=expiry_seconds,
        )
        return url

    async def delete(self, bucket: str, key: str) -> None:
        """Permanently remove an object from storage."""
        session = self._get_session()
        async with session.client("s3", **self._client_kwargs) as s3:
            await s3.delete_object(Bucket=bucket, Key=key)

        log.info("storage_delete_success", bucket=bucket, key=key)

    async def exists(self, bucket: str, key: str) -> bool:
        """Check whether an object exists in storage."""
        try:
            session = self._get_session()
            async with session.client("s3", **self._client_kwargs) as s3:
                await s3.head_object(Bucket=bucket, Key=key)
            return True
        except Exception:  # noqa: BLE001
            return False

    async def get_object_size(self, bucket: str, key: str) -> int:
        """Return the byte size of an object, or 0 if not found."""
        try:
            session = self._get_session()
            async with session.client("s3", **self._client_kwargs) as s3:
                resp = await s3.head_object(Bucket=bucket, Key=key)
            return int(resp.get("ContentLength", 0))
        except Exception:  # noqa: BLE001
            return 0


class MemoryStorageAdapter:
    """
    In-memory storage adapter for unit tests — no external services required.

    Stores uploaded objects in a dict keyed by (bucket, key).
    Pre-signed URLs are fake but deterministic.
    """

    def __init__(self) -> None:
        self._store: dict[tuple[str, str], tuple[bytes, str, dict]] = {}

    async def upload(
        self,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> str:
        self._store[(bucket, key)] = (data, content_type, metadata or {})
        return key

    async def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expiry_seconds: int = 900,
        filename: str | None = None,
    ) -> str:
        if (bucket, key) not in self._store:
            raise KeyError(f"Object not found: bucket={bucket!r} key={key!r}")
        fname = f"?filename={filename}" if filename else ""
        return f"https://storage.test/{bucket}/{key}{fname}"

    async def delete(self, bucket: str, key: str) -> None:
        self._store.pop((bucket, key), None)

    async def exists(self, bucket: str, key: str) -> bool:
        return (bucket, key) in self._store

    async def get_object_size(self, bucket: str, key: str) -> int:
        item = self._store.get((bucket, key))
        return len(item[0]) if item else 0

    def get_data(self, bucket: str, key: str) -> bytes | None:
        """Helper for tests: retrieve raw stored bytes."""
        item = self._store.get((bucket, key))
        return item[0] if item else None

    def clear(self) -> None:
        """Reset all stored objects."""
        self._store.clear()
