#!/usr/bin/env bash
# ============================================================
# IDS SupplyOS — Secret Rotation Helper
# Generates new cryptographically secure values for secrets.
# ============================================================
# Usage: bash infra/scripts/rotate_secrets.sh
# Output: Print new values to stdout — copy to .env manually.
# ============================================================

set -euo pipefail

echo ""
echo "  IDS SupplyOS — New Secret Values"
echo "  Copy these into your .env file (server-side secrets manager in production)"
echo ""

APP_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
JWT_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")
DB_PASSWORD=$(python3 -c "
import secrets, string
chars = string.ascii_letters + string.digits + '!@#\$%'
print(''.join(secrets.choice(chars) for _ in range(32)))
")
STORAGE_SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")

echo "  APP_SECRET_KEY=${APP_SECRET_KEY}"
echo "  JWT_SECRET_KEY=${JWT_SECRET_KEY}"
echo "  POSTGRES_PASSWORD=${DB_PASSWORD}"
echo "  STORAGE_SECRET_KEY=${STORAGE_SECRET}"
echo ""
echo "  ⚠  These values are printed once. Store them securely."
echo "     After updating .env, restart all services and re-login."
echo ""
