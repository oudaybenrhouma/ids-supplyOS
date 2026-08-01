"""
Unit tests for security utilities — password hashing, JWT, CSRF.
"""
import time
import pytest

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    generate_csrf_token,
    verify_csrf_token,
)
from app.core.errors import AuthenticationError


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        plain = "SecurePassword1"
        hashed = hash_password(plain)
        assert hashed != plain

    def test_verify_correct_password(self):
        plain = "SecurePassword1"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed)

    def test_verify_wrong_password(self):
        hashed = hash_password("SecurePassword1")
        assert not verify_password("WrongPassword1", hashed)

    def test_different_hashes_for_same_password(self):
        """bcrypt uses random salt — same input → different hash."""
        h1 = hash_password("SecurePassword1")
        h2 = hash_password("SecurePassword1")
        assert h1 != h2


class TestJWTTokens:
    def test_access_token_round_trip(self):
        token = create_access_token(
            user_id="user-123",
            role="IDS_SALES",
            organization_id="org-456",
        )
        payload = decode_access_token(token)
        assert payload["sub"] == "user-123"
        assert payload["role"] == "IDS_SALES"
        assert payload["org_id"] == "org-456"
        assert payload["type"] == "access"

    def test_refresh_token_round_trip(self):
        token = create_refresh_token(user_id="user-123")
        payload = decode_refresh_token(token)
        assert payload["sub"] == "user-123"
        assert payload["type"] == "refresh"

    def test_access_token_rejects_refresh_token(self):
        """A refresh token must not be accepted as an access token."""
        refresh_token = create_refresh_token(user_id="user-123")
        with pytest.raises(AuthenticationError):
            decode_access_token(refresh_token)

    def test_refresh_token_rejects_access_token(self):
        access_token = create_access_token(user_id="user-123", role="IDS_SALES")
        with pytest.raises(AuthenticationError):
            decode_refresh_token(access_token)

    def test_invalid_token_raises_auth_error(self):
        with pytest.raises(AuthenticationError):
            decode_access_token("not.a.valid.token")

    def test_tampered_token_raises_auth_error(self):
        token = create_access_token(user_id="user-123", role="IDS_SALES")
        # Tamper with the signature
        parts = token.split(".")
        parts[-1] = "tampered"
        with pytest.raises(AuthenticationError):
            decode_access_token(".".join(parts))


class TestCSRF:
    def test_generate_csrf_returns_string(self):
        token = generate_csrf_token()
        assert isinstance(token, str)
        assert len(token) >= 32

    def test_csrf_tokens_are_unique(self):
        t1 = generate_csrf_token()
        t2 = generate_csrf_token()
        assert t1 != t2

    def test_csrf_verify_matching_tokens(self):
        token = generate_csrf_token()
        assert verify_csrf_token(token, token)

    def test_csrf_verify_mismatching_tokens(self):
        t1 = generate_csrf_token()
        t2 = generate_csrf_token()
        assert not verify_csrf_token(t1, t2)
