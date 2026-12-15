"""In-memory, tenant-scoped verified session and password-attempt throttle.

No persistent storage: sessions and attempt counters live in process memory.
"""
import os
import time
from typing import Dict, List, Optional, Tuple

SESSION_TTL_SECONDS = int(os.getenv("VERIFIED_SESSION_TTL_SECONDS", "600"))
MAX_ATTEMPTS = int(os.getenv("PASSWORD_MAX_ATTEMPTS", "5"))
LOCK_WINDOW_SECONDS = int(os.getenv("PASSWORD_LOCK_WINDOW_SECONDS", "900"))

# (tenant_id, member_id, sender_phone) -> expiry_timestamp
_VERIFIED_SESSIONS: Dict[Tuple[str, str, str], float] = {}

# (tenant_id, member_key) -> list of failure timestamps within LOCK_WINDOW_SECONDS
_FAILED_ATTEMPTS: Dict[Tuple[str, str], List[float]] = {}


def grant_verified_session(
    tenant_id: str,
    member_id: str,
    sender_phone: str,
    ttl_seconds: Optional[int] = None,
) -> None:
    ttl = ttl_seconds if ttl_seconds is not None else SESSION_TTL_SECONDS
    key = (str(tenant_id), str(member_id), str(sender_phone))
    _VERIFIED_SESSIONS[key] = time.time() + ttl


def is_session_verified(tenant_id: str, member_id: str, sender_phone: str) -> bool:
    key = (str(tenant_id), str(member_id), str(sender_phone))
    exp = _VERIFIED_SESSIONS.get(key)
    if exp is None:
        return False
    if exp < time.time():
        _VERIFIED_SESSIONS.pop(key, None)
        return False
    return True


def revoke_verified_session(
    tenant_id: str,
    member_id: Optional[str] = None,
    sender_phone: Optional[str] = None,
) -> None:
    to_delete = [
        k for k in _VERIFIED_SESSIONS
        if k[0] == str(tenant_id)
        and (member_id is None or k[1] == str(member_id))
        and (sender_phone is None or k[2] == str(sender_phone))
    ]
    for k in to_delete:
        _VERIFIED_SESSIONS.pop(k, None)


def _prune_attempts(key: Tuple[str, str], now: float) -> List[float]:
    attempts = [t for t in _FAILED_ATTEMPTS.get(key, []) if now - t < LOCK_WINDOW_SECONDS]
    if attempts:
        _FAILED_ATTEMPTS[key] = attempts
    else:
        _FAILED_ATTEMPTS.pop(key, None)
    return attempts


def check_lock_status(tenant_id: str, member_key: str) -> Tuple[bool, int]:
    """Return (is_locked, attempts_left)."""
    now = time.time()
    attempts = _prune_attempts((str(tenant_id), str(member_key)), now)
    left = max(0, MAX_ATTEMPTS - len(attempts))
    return (len(attempts) >= MAX_ATTEMPTS, left)


def record_failed_attempt(tenant_id: str, member_key: str) -> Tuple[bool, int]:
    """Record a failed password attempt and return (is_now_locked, attempts_left)."""
    now = time.time()
    key = (str(tenant_id), str(member_key))
    attempts = _prune_attempts(key, now)
    attempts.append(now)
    _FAILED_ATTEMPTS[key] = attempts
    left = max(0, MAX_ATTEMPTS - len(attempts))
    return (len(attempts) >= MAX_ATTEMPTS, left)


def clear_failed_attempts(tenant_id: str, member_key: str) -> None:
    _FAILED_ATTEMPTS.pop((str(tenant_id), str(member_key)), None)
