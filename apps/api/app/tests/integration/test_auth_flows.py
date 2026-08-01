"""
Integration tests — Authentication Flows.

Verifies login, token refresh, logout, and session revocation.

Requires: running PostgreSQL (mark: integration).
"""
from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration]


@pytest.mark.skip(reason="Implemented in Milestone 2 — requires seeded user")
async def test_login_success_sets_cookies(api_client, db_session):
    """
    POST /api/v1/auth/login with valid credentials must:
      - Return HTTP 200
      - Return { access_token, token_type, expires_in }
      - Set ids_access, ids_refresh, ids_csrf cookies
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 2")
async def test_login_failure_wrong_password(api_client):
    """
    POST /api/v1/auth/login with wrong password must return 401
    with code AUTHENTICATION_FAILED. Must not hint which field is wrong.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 2")
async def test_login_deactivated_user(api_client, db_session):
    """A deactivated user must receive 401 on login."""
    pass


@pytest.mark.skip(reason="Implemented in Milestone 2")
async def test_refresh_rotates_token(api_client, db_session):
    """
    POST /api/v1/auth/refresh must:
      - Return a new access token
      - Revoke the old refresh token
      - Set new cookies
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 2")
async def test_logout_revokes_session(api_client, db_session):
    """
    POST /api/v1/auth/logout must revoke the current session.
    Subsequent refresh with the same token must return 401.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 2")
async def test_me_returns_correct_user(api_client, db_session):
    """
    GET /api/v1/auth/me must return the authenticated user's data
    and permission list. Must never return hashed_password or mfa_secret.
    """
    pass
