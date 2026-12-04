"""
Cache Manager supporting both in-memory TTL/LRU and Redis distributed caching.
Supports tenant-isolated key namespacing, binary media caching, and seamless failover to in-memory if Redis is offline or not configured.
"""

import base64
from collections import OrderedDict
import os
import threading
import time
import json
import logging
from typing import Any, Optional
from app.core.config import settings

logger = logging.getLogger("cache_manager")


def _active_tenant(tenant_id: Optional[str] = None) -> str:
    if tenant_id:
        return str(tenant_id).strip().lower()
    from app.services.tenant_manager import tenant_manager
    return tenant_manager.get_current_tenant_id()


class HybridCacheManager:
    def __init__(self, max_bytes_entries: int = 512):
        self._memory_cache: dict[str, tuple[Any, float]] = {}
        self._bytes_cache: OrderedDict[str, tuple[bytes, float]] = OrderedDict()
        self._max_bytes_entries = max_bytes_entries
        self._lock = threading.RLock()
        self._pin_attempts: dict[str, int] = {}
        self._locked_users: dict[str, float] = {}
        self._redis_client = None
        self._use_redis = False

        redis_url = getattr(settings, "REDIS_URL", None) or os.getenv("REDIS_URL")
        if redis_url:
            try:
                import redis
                self._redis_client = redis.from_url(redis_url, decode_responses=True)
                self._redis_client.ping()
                self._use_redis = True
                logger.info(f"Connected to Redis cache at {redis_url}")
            except Exception as e:
                logger.warning(f"Redis connection failed, falling back to in-memory cache: {e}")
                self._use_redis = False

    def _scoped_key(self, key: str, tenant_id: Optional[str] = None) -> str:
        if key.startswith("global:") or key.startswith("t:"):
            return key
        tid = _active_tenant(tenant_id)
        return f"t:{tid}:{key}"

    def set(self, key: str, value: Any, ttl_seconds: int = 900, tenant_id: Optional[str] = None) -> None:
        """Store value with TTL (default 15 minutes), scoped per tenant."""
        scoped = self._scoped_key(key, tenant_id=tenant_id)
        if self._use_redis and self._redis_client:
            try:
                val_str = json.dumps(value) if isinstance(value, (dict, list, bool, int, float)) else str(value)
                self._redis_client.setex(scoped, ttl_seconds, val_str)
                return
            except Exception as e:
                logger.error(f"Redis set failed, falling back to in-memory: {e}")
                self._use_redis = False

        # In-memory fallback
        expires_at = time.time() + ttl_seconds
        with self._lock:
            self._memory_cache[scoped] = (value, expires_at)

    def get(self, key: str, tenant_id: Optional[str] = None) -> Optional[Any]:
        """Retrieve unexpired tenant-scoped value."""
        scoped = self._scoped_key(key, tenant_id=tenant_id)
        if self._use_redis and self._redis_client:
            try:
                val = self._redis_client.get(scoped)
                if val is not None:
                    try:
                        return json.loads(val)
                    except Exception:
                        return val
                return None
            except Exception as e:
                logger.error(f"Redis get failed, falling back to in-memory: {e}")
                self._use_redis = False

        # In-memory lookup
        with self._lock:
            if scoped in self._memory_cache:
                value, expires_at = self._memory_cache[scoped]
                if time.time() < expires_at:
                    return value
                del self._memory_cache[scoped]
        return None

    def delete(self, key: str, tenant_id: Optional[str] = None) -> None:
        """Invalidate tenant-scoped key."""
        scoped = self._scoped_key(key, tenant_id=tenant_id)
        if self._use_redis and self._redis_client:
            try:
                self._redis_client.delete(scoped)
            except Exception as e:
                logger.error(f"Redis delete failed, falling back to in-memory: {e}")
                self._use_redis = False
        with self._lock:
            self._memory_cache.pop(scoped, None)
            self._bytes_cache.pop(scoped, None)

    def set_bytes(self, key: str, data: bytes, ttl_seconds: int = 3600, tenant_id: Optional[str] = None) -> None:
        """Store binary media bytes in bounded L1 LRU and optional L2 Redis."""
        scoped = self._scoped_key(key, tenant_id=tenant_id)
        expires_at = time.time() + ttl_seconds
        with self._lock:
            self._bytes_cache[scoped] = (data, expires_at)
            self._bytes_cache.move_to_end(scoped)
            while len(self._bytes_cache) > self._max_bytes_entries:
                self._bytes_cache.popitem(last=False)

        if self._use_redis and self._redis_client:
            try:
                encoded = base64.b64encode(data).decode("ascii")
                self._redis_client.setex(scoped, ttl_seconds, encoded)
            except Exception as e:
                logger.error(f"Redis set_bytes failed, falling back to in-memory: {e}")
                self._use_redis = False

    def get_bytes(self, key: str, ttl_seconds: int = 3600, tenant_id: Optional[str] = None) -> Optional[bytes]:
        """Retrieve binary media bytes from L1 LRU, falling back to L2 Redis."""
        scoped = self._scoped_key(key, tenant_id=tenant_id)
        now = time.time()
        with self._lock:
            entry = self._bytes_cache.get(scoped)
            if entry is not None:
                data, expires_at = entry
                if now < expires_at:
                    self._bytes_cache.move_to_end(scoped)
                    return data
                self._bytes_cache.pop(scoped, None)

        if self._use_redis and self._redis_client:
            try:
                encoded = self._redis_client.get(scoped)
                if encoded:
                    data = base64.b64decode(encoded)
                    ttl_rem = self._redis_client.ttl(scoped)
                    effective_ttl = ttl_rem if isinstance(ttl_rem, int) and ttl_rem > 0 else ttl_seconds
                    with self._lock:
                        self._bytes_cache[scoped] = (data, now + effective_ttl)
                        self._bytes_cache.move_to_end(scoped)
                        while len(self._bytes_cache) > self._max_bytes_entries:
                            self._bytes_cache.popitem(last=False)
                    return data
            except Exception as e:
                logger.error(f"Redis get_bytes failed, falling back to in-memory: {e}")
                self._use_redis = False
        return None

    def delete_prefix(self, prefix: str, tenant_id: Optional[str] = None) -> None:
        """Invalidate all keys starting with prefix for the active or specified tenant."""
        scoped_prefix = self._scoped_key(prefix, tenant_id=tenant_id)
        with self._lock:
            for k in [k for k in self._memory_cache if k.startswith(scoped_prefix)]:
                self._memory_cache.pop(k, None)
            for k in [k for k in self._bytes_cache if k.startswith(scoped_prefix)]:
                self._bytes_cache.pop(k, None)

        if self._use_redis and self._redis_client:
            try:
                keys = list(self._redis_client.scan_iter(match=f"{scoped_prefix}*", count=100))
                if keys:
                    self._redis_client.delete(*keys)
            except Exception as e:
                logger.error(f"Redis delete_prefix failed, falling back to in-memory: {e}")
                self._use_redis = False

    # Password verification throttling and lockout (tenant-scoped, backed by Redis/in-memory)
    def record_failed_password_attempt(self, tenant_id: str, user_id: str, sender_phone: str, max_attempts: int = 5, lock_seconds: int = 900) -> int:
        """
        Record a failed password attempt for user & sender phone.
        Locks member for lock_seconds (default 15 mins) upon reaching max_attempts.
        Returns the number of attempts made so far.
        """
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        scoped_key = f"pwd_fail:{tenant_id}:{user_id}:{clean_sender}"
        lock_key = f"pwd_lock:{tenant_id}:{user_id}:{clean_sender}"

        current = self.get(scoped_key, tenant_id=tenant_id)
        attempts = int(current or 0) + 1
        self.set(scoped_key, attempts, ttl_seconds=lock_seconds, tenant_id=tenant_id)

        if attempts >= max_attempts:
            self.set(lock_key, time.time() + lock_seconds, ttl_seconds=lock_seconds, tenant_id=tenant_id)
            logger.warning(f"Password Lockout: Member {user_id} locked on sender {clean_sender} after {attempts} failed attempts.")
        return attempts

    def is_password_locked(self, tenant_id: str, user_id: str, sender_phone: str) -> bool:
        """Check if user/sender is temporarily locked due to excessive failed password attempts."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        lock_key = f"pwd_lock:{tenant_id}:{user_id}:{clean_sender}"
        lock_exp = self.get(lock_key, tenant_id=tenant_id)
        if lock_exp:
            if time.time() < float(lock_exp):
                return True
            self.delete(lock_key, tenant_id=tenant_id)
        return False

    def reset_failed_password_attempts(self, tenant_id: str, user_id: str, sender_phone: str) -> None:
        """Reset failed password attempts counter and lock on successful authentication."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        self.delete(f"pwd_fail:{tenant_id}:{user_id}:{clean_sender}", tenant_id=tenant_id)
        self.delete(f"pwd_lock:{tenant_id}:{user_id}:{clean_sender}", tenant_id=tenant_id)

    # PIN security and account lockout (tenant-scoped)
    def record_failed_pin(self, user_id: str, tenant_id: Optional[str] = None) -> int:
        scoped_uid = self._scoped_key(str(user_id), tenant_id=tenant_id)
        attempts = self._pin_attempts.get(scoped_uid, 0) + 1
        self._pin_attempts[scoped_uid] = attempts
        if attempts >= int(os.getenv("MAX_PIN_ATTEMPTS", "3")):
            self._locked_users[scoped_uid] = time.time() + 900  # 15 min lock
        return attempts

    def reset_failed_pin(self, user_id: str, tenant_id: Optional[str] = None) -> None:
        scoped_uid = self._scoped_key(str(user_id), tenant_id=tenant_id)
        self._pin_attempts.pop(scoped_uid, None)

    def is_user_locked(self, user_id: str, tenant_id: Optional[str] = None) -> bool:
        scoped_uid = self._scoped_key(str(user_id), tenant_id=tenant_id)
        if scoped_uid in self._locked_users:
            if time.time() < self._locked_users[scoped_uid]:
                return True
            else:
                del self._locked_users[scoped_uid]
                self.reset_failed_pin(user_id, tenant_id=tenant_id)
        return False

    def set_verified_session(self, tenant_id: str, user_id: str, sender_phone: str, ttl_seconds: int = 600) -> None:
        """Record server-side verified session key for authenticated actions (TTL default 10 mins)."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        key = f"auth_session:{tenant_id}:{user_id}:{clean_sender}"
        self.set(key, True, ttl_seconds=ttl_seconds, tenant_id=tenant_id)
        logger.info(f"Verified Session: Granted for member {user_id} on sender {clean_sender} (TTL: {ttl_seconds}s)")

    def is_session_verified(self, tenant_id: str, user_id: str, sender_phone: str) -> bool:
        """Check if active verified session exists for member and sender phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        key = f"auth_session:{tenant_id}:{user_id}:{clean_sender}"
        return bool(self.get(key, tenant_id=tenant_id))

    def revoke_verified_session(self, tenant_id: str, user_id: str, sender_phone: str) -> None:
        """Revoke verified session upon logout or sensitive credential change."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        key = f"auth_session:{tenant_id}:{user_id}:{clean_sender}"
        self.delete(key, tenant_id=tenant_id)
        logger.info(f"Verified Session: Revoked for member {user_id} on sender {clean_sender}")

    def lock_session(self, user_id: str, ttl_seconds: int = 86400) -> None:
        """Lock user session so sensitive data requires PIN / re-auth."""
        self.set(f"session_lock:{user_id}", True, ttl_seconds=ttl_seconds)

    def unlock_session(self, user_id: str) -> None:
        """Unlock user session."""
        self.delete(f"session_lock:{user_id}")

    def is_session_locked(self, user_id: str) -> bool:
        """Check if user explicitly logged out / locked their session."""
        return bool(self.get(f"session_lock:{user_id}"))

    def get_session_epoch(self, user_id: str, timeout_seconds: int = 900) -> int:
        """Get current session epoch; automatically increments if user was idle > timeout_seconds (default 15 mins)."""
        now = time.time()
        last_active = self.get(f"last_seen:{user_id}")
        curr_epoch = self.get(f"epoch:{user_id}")
        epoch = int(curr_epoch) if curr_epoch else 1

        # If more than 15 minutes have passed since last interaction, bump epoch to wipe memory
        if last_active is not None:
            try:
                elapsed = now - float(last_active)
                if elapsed > timeout_seconds:
                    epoch += 1
                    self.set(f"epoch:{user_id}", epoch, ttl_seconds=86400 * 30)
                    logger.info(f"User {user_id} idle for {elapsed:.1f}s (> {timeout_seconds}s). Session epoch bumped to {epoch} (15-min memory reset).")
            except Exception as e:
                logger.error(f"Error checking session inactivity: {e}")

        # Update last seen timestamp with 1-day TTL
        self.set(f"last_seen:{user_id}", now, ttl_seconds=86400)
        return epoch

    def increment_session_epoch(self, user_id: str) -> int:
        """Manually increment conversation session counter to instantly wipe memory."""
        curr_epoch = self.get(f"epoch:{user_id}")
        epoch = int(curr_epoch) if curr_epoch else 1
        new_epoch = epoch + 1
        self.set(f"epoch:{user_id}", new_epoch, ttl_seconds=86400 * 30)
        self.set(f"last_seen:{user_id}", time.time(), ttl_seconds=86400)
        logger.info(f"Manual session reset for {user_id}. New epoch: {new_epoch}")
        return new_epoch

    def set_simulate_guest(self, user_id: str, enabled: bool = True) -> None:
        """Toggle temporary Guest simulation mode for dev testing."""
        if enabled:
            self.set(f"sim_guest:{user_id}", True, ttl_seconds=3600)
        else:
            self.delete(f"sim_guest:{user_id}")

    def is_simulating_guest(self, user_id: str) -> bool:
        """Check if user is in simulated Guest mode."""
        return bool(self.get(f"sim_guest:{user_id}"))

    def set_phone_alias(self, sender_phone: str, registered_phone: str, ttl_seconds: int = 86400 * 365) -> None:
        """Map incoming sender phone (e.g. WhatsApp) to the registered member phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        clean_target = str(registered_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        if clean_sender and clean_target:
            self.set(f"phone_alias:{clean_sender}", clean_target, ttl_seconds=ttl_seconds)
            # Invalidate cached availability & identity mapping for both phones immediately
            self.delete(f"avail:{clean_sender}")
            self.delete(f"identity_map:{clean_sender}")
            self.delete(f"avail:{clean_target}")
            self.delete(f"identity_map:{clean_target}")
            logger.info(f"Identity Link: Mapped sender {clean_sender} -> member {clean_target} and invalidated caches")

    def get_phone_alias(self, sender_phone: str) -> Optional[str]:
        """Resolve any linked member phone for the incoming sender phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        if not clean_sender:
            return None
        alias = self.get(f"phone_alias:{clean_sender}")
        return str(alias).strip() if alias else None

    def remove_phone_alias(self, sender_phone: str) -> None:
        """Remove linked alias mapping for a sender phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        if clean_sender:
            old_alias = self.get_phone_alias(clean_sender)
            self.delete(f"phone_alias:{clean_sender}")
            self.delete(f"avail:{clean_sender}")
            self.delete(f"identity_map:{clean_sender}")
            if old_alias:
                self.delete(f"avail:{old_alias}")
                self.delete(f"identity_map:{old_alias}")
            logger.info(f"Identity Link: Removed alias for sender {clean_sender} and invalidated caches")

# Global Singleton
cache_manager = HybridCacheManager()
