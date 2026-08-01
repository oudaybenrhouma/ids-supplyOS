#!/usr/bin/env bash
# ============================================================
# IDS SupplyOS — MinIO Bucket Initialisation (local dev)
# Run after `make infra` to create the required storage buckets.
# ============================================================

set -euo pipefail

MINIO_HOST="${STORAGE_ENDPOINT:-http://localhost:9000}"
MINIO_USER="${STORAGE_ACCESS_KEY:-ids_minio_user}"
MINIO_PASS="${STORAGE_SECRET_KEY:-ids_minio_local_secret}"
ALIAS="ids-local"

# ---- Check mc is available ---------------------------------
if ! command -v mc &>/dev/null; then
  echo "Error: MinIO client (mc) not found."
  echo "Install: https://dl.min.io/client/mc/release/"
  exit 1
fi

# ---- Configure alias ----------------------------------------
echo "→ Configuring MinIO alias '${ALIAS}' → ${MINIO_HOST}"
mc alias set "${ALIAS}" "${MINIO_HOST}" "${MINIO_USER}" "${MINIO_PASS}" --quiet

# ---- Create buckets -----------------------------------------
BUCKETS=(
  "ids-documents"
  "ids-products"
  "ids-exports"
)

for bucket in "${BUCKETS[@]}"; do
  if mc ls "${ALIAS}/${bucket}" &>/dev/null; then
    echo "  ✓ Bucket '${bucket}' already exists — skipping"
  else
    mc mb "${ALIAS}/${bucket}"
    echo "  ✓ Created bucket '${bucket}'"
  fi
  # Ensure bucket is private (no public access)
  mc anonymous set none "${ALIAS}/${bucket}"
done

echo ""
echo "✓ All MinIO buckets ready"
echo "  MinIO console: http://localhost:9001"
