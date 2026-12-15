"""Tests for 04_PASSWORD_VERIFY_AND_SESSION.md: verified session, throttle, and verify_password."""
import time
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.verified_session import (
    grant_verified_session,
    is_session_verified,
    revoke_verified_session,
    check_lock_status,
    record_failed_attempt,
    clear_failed_attempts,
    MAX_ATTEMPTS,
)

client = TestClient(app)


def test_verified_session_isolation_and_expiry():
    grant_verified_session("oasis", "u1", "60111111111", ttl_seconds=60)
    assert is_session_verified("oasis", "u1", "60111111111") is True
    # Sender B or another member or another tenant must not be verified
    assert is_session_verified("oasis", "u1", "60222222222") is False
    assert is_session_verified("oasis", "u2", "60111111111") is False
    assert is_session_verified("acme", "u1", "60111111111") is False

    revoke_verified_session("oasis", member_id="u1")
    assert is_session_verified("oasis", "u1", "60111111111") is False

    # Expired session
    grant_verified_session("oasis", "u1", "60111111111", ttl_seconds=-1)
    assert is_session_verified("oasis", "u1", "60111111111") is False


def test_password_throttle_locks_on_fifth_attempt():
    clear_failed_attempts("oasis", "u_lock")
    for i in range(MAX_ATTEMPTS - 1):
        locked, left = record_failed_attempt("oasis", "u_lock")
        assert locked is False
        assert left == MAX_ATTEMPTS - (i + 1)

    locked, left = record_failed_attempt("oasis", "u_lock")
    assert locked is True
    assert left == 0

    is_locked, left_now = check_lock_status("oasis", "u_lock")
    assert is_locked is True
    assert left_now == 0

    # Other tenant is not locked
    other_locked, _ = check_lock_status("acme", "u_lock")
    assert other_locked is False
    clear_failed_attempts("oasis", "u_lock")


def test_verify_password_requires_client_key(monkeypatch):
    monkeypatch.setenv("ALLOWED_CLIENT_API_KEYS", "valid-client-key")
    res = client.post(
        "/api/v2/security/verify_password",
        json={"sender_phone": "60123456789", "password": "secret"},
    )
    assert res.status_code == 403
