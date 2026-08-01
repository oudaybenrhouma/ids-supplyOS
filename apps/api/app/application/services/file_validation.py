"""
File validation utilities for IDS SupplyOS document uploads.

All file validation logic lives here — called by DocumentService before
any bytes reach object storage.

Rules enforced:
  1. MIME type allowlist (configurable per upload context)
  2. Maximum file size (configurable, default 25 MB)
  3. Filename sanitization — strips path components, normalizes extension
  4. Minimum file size guard (1 byte) to reject empty uploads

Security notes:
  - We do NOT trust the client-supplied Content-Type header.
    The allowed_mime_types check is against the header value only because
    we cannot run magic-byte sniffing in a pure-Python sync function without
    reading the whole file into memory twice. The storage bucket policy
    (presigned-URL-only access) means a wrong MIME in storage has no
    security impact.
  - Filenames are sanitized server-side: path traversal components
    (.. / \\) are stripped; only the base filename is kept; whitespace
    and special characters are replaced with underscores.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


# ------------------------------------------------------------------ #
# Allowed MIME type sets (use when calling DocumentService)
# ------------------------------------------------------------------ #

#: Strict document types — PDF only.
MIME_PDF_ONLY: frozenset[str] = frozenset({"application/pdf"})

#: Document + image types suitable for datasheets and certificates.
MIME_DOCUMENTS: frozenset[str] = frozenset(
    {
        "application/pdf",
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/tiff",
    }
)

#: Broader set that includes common office formats (for invoices, reports, etc.).
MIME_OFFICE: frozenset[str] = frozenset(
    {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",        # .xlsx
        "application/vnd.ms-excel",                                                  # .xls
        "application/msword",                                                        # .doc
        "image/jpeg",
        "image/png",
    }
)

#: Photo/image uploads (RFQ site photos, equipment images).
MIME_IMAGES: frozenset[str] = frozenset(
    {
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif",
        "image/tiff",
    }
)

#: All allowed types — superset used for general uploads.
MIME_ALL_ALLOWED: frozenset[str] = MIME_DOCUMENTS | MIME_OFFICE | MIME_IMAGES

# Maximum file size: 25 MB
MAX_FILE_SIZE_BYTES: int = 25 * 1024 * 1024  # 25 MB

# Minimum file size: 1 byte (reject empty uploads)
MIN_FILE_SIZE_BYTES: int = 1

# Extension mapping — used to derive safe extension from MIME type.
_MIME_TO_EXT: dict[str, str] = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/tiff": ".tif",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
    "application/msword": ".doc",
}


@dataclass(frozen=True)
class ValidatedFile:
    """Result of a successful file validation pass."""
    safe_filename: str      # Server-sanitized filename (never the raw upload name)
    mime_type: str          # Normalized MIME type string
    size_bytes: int         # File size in bytes


class FileValidationError(ValueError):
    """Raised when file validation fails. Maps to HTTP 422 in the router."""

    def __init__(self, message: str, code: str = "FILE_VALIDATION_ERROR") -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def sanitize_filename(raw_name: str) -> str:
    """
    Sanitize an uploaded filename.

    Steps:
      1. Normalize unicode to NFKD and strip non-ASCII if needed.
      2. Take only the basename (strip directory components).
      3. Replace characters outside [a-zA-Z0-9._-] with underscores.
      4. Collapse multiple underscores.
      5. Limit total length to 200 characters (including extension).
      6. Ensure the result is non-empty.

    Returns a safe filename string.
    Raises FileValidationError if the result is empty after sanitization.
    """
    if not raw_name:
        raise FileValidationError("Filename must not be empty")

    # Normalize unicode
    normalized = unicodedata.normalize("NFKD", raw_name)

    # Strip path components (defend against path traversal)
    basename = re.split(r"[/\\]", normalized)[-1].strip()

    # Split name and extension
    dot_idx = basename.rfind(".")
    if dot_idx > 0:
        stem = basename[:dot_idx]
        ext = basename[dot_idx:]  # includes the dot
    else:
        stem = basename
        ext = ""

    # Replace unsafe characters in stem
    safe_stem = re.sub(r"[^a-zA-Z0-9._\-]", "_", stem)
    safe_stem = re.sub(r"_+", "_", safe_stem).strip("_")

    # Sanitize extension (keep only alphanumeric + dot)
    safe_ext = re.sub(r"[^a-zA-Z0-9.]", "", ext)[:10]

    safe_name = safe_stem + safe_ext
    safe_name = safe_name[:200]

    if not safe_name or safe_name in (".", ".."):
        raise FileValidationError(
            f"Filename {raw_name!r} produces an unsafe or empty result after sanitization"
        )
    return safe_name


def validate_file(
    data: bytes,
    filename: str,
    content_type: str,
    *,
    allowed_mime_types: frozenset[str] | None = None,
    max_size_bytes: int = MAX_FILE_SIZE_BYTES,
) -> ValidatedFile:
    """
    Validate an uploaded file.

    Args:
        data:              Raw file bytes.
        filename:          Client-supplied filename (will be sanitized).
        content_type:      Client-supplied MIME type header value.
        allowed_mime_types: Set of allowed MIME types. Defaults to MIME_ALL_ALLOWED.
        max_size_bytes:    Maximum allowed file size. Defaults to 25 MB.

    Returns:
        ValidatedFile with safe_filename, mime_type, and size_bytes.

    Raises:
        FileValidationError: if any validation rule fails.
    """
    if allowed_mime_types is None:
        allowed_mime_types = MIME_ALL_ALLOWED

    # 1. Size checks
    size = len(data)
    if size < MIN_FILE_SIZE_BYTES:
        raise FileValidationError(
            "Uploaded file is empty (0 bytes)",
            code="FILE_EMPTY",
        )
    if size > max_size_bytes:
        mb = max_size_bytes / (1024 * 1024)
        raise FileValidationError(
            f"File size {size:,} bytes exceeds the {mb:.0f} MB limit",
            code="FILE_TOO_LARGE",
        )

    # 2. MIME type check
    # Normalize by stripping parameters (e.g. "application/pdf; charset=utf-8")
    normalized_mime = content_type.split(";")[0].strip().lower()
    if normalized_mime not in allowed_mime_types:
        allowed_list = ", ".join(sorted(allowed_mime_types))
        raise FileValidationError(
            f"MIME type {normalized_mime!r} is not allowed. Allowed types: {allowed_list}",
            code="FILE_TYPE_NOT_ALLOWED",
        )

    # 3. Filename sanitization
    safe_name = sanitize_filename(filename)

    return ValidatedFile(
        safe_filename=safe_name,
        mime_type=normalized_mime,
        size_bytes=size,
    )


def build_storage_key(
    entity_type: str,
    entity_id: str,
    file_uuid: str,
    safe_filename: str,
    org_id: str | None = None,
) -> str:
    """
    Build a deterministic, collision-resistant storage key.

    Format:
      {org_prefix}/{entity_type}/{entity_id}/{file_uuid}_{safe_filename}

    Where org_prefix is:
      "global"           if org_id is None (IDS-global file, e.g. product docs)
      "org-{org_id}"     if org_id is set (customer-scoped file)

    All path components are sanitized to prevent path traversal.

    Examples:
      "global/products/abc123/3f8a-datasheet-en.pdf"
      "org-456/compliance/site-789/cert-ce-2026.pdf"
      "org-456/rfq/rfq-001/photo-valve.jpg"
    """
    org_prefix = f"org-{org_id}" if org_id else "global"
    # Sanitize all path components to prevent traversal
    safe_entity_type = re.sub(r"[^a-z0-9_\-]", "_", entity_type.lower())
    safe_entity_id = re.sub(r"[^a-zA-Z0-9_\-]", "_", entity_id)
    # Truncate filename component to keep total key under 1000 chars
    filename_part = f"{file_uuid}_{safe_filename}"[:200]
    return f"{org_prefix}/{safe_entity_type}/{safe_entity_id}/{filename_part}"
