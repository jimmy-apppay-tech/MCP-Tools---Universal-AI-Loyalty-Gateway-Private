"""
Cache Manager supporting both in-memory TTL and Redis distributed caching.
Supports seamless failover to in-memory if Redis is offline or not configured.
"""

import time
import json
import logging
from typing import Any, Optional
from app.core.config import settings

logger = logging.getLogger("cache_manager")

class HybridCacheManager:
    def __init__(self):
        self._memory_cache = {}
        self._pin_attempts = {}
        self._locked_users = {}
        self._redis_client = None
        self._use_redis = False

        redis_url = getattr(settings, "REDIS_URL", None)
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

    def set(self, key: str, value: Any, ttl_seconds: int = 900) -> None:
        """Store value with TTL (default 15 minutes)."""
        if self._use_redis and self._redis_client:
            try:
                val_str = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
                self._redis_client.setex(key, ttl_seconds, val_str)
                return
            except Exception as e:
                logger.error(f"Redis set failed: {e}")

        # In-memory fallback
        expires_at = time.time() + ttl_seconds
        self._memory_cache[key] = (value, expires_at)

    def get(self, key: str) -> Optional[Any]:
        """Retrieve unexpired value."""
        if self._use_redis and self._redis_client:
            try:
                val = self._redis_client.get(key)
                if val is not None:
                    try:
                        return json.loads(val)
                    except Exception:
                        return val
                return None
            except Exception as e:
                logger.error(f"Redis get failed: {e}")

        # In-memory lookup
        if key in self._memory_cache:
            value, expires_at = self._memory_cache[key]
            if time.time() < expires_at:
                return value
            else:
                del self._memory_cache[key]
        return None

    def delete(self, key: str) -> None:
        """Invalidate key."""
        if self._use_redis and self._redis_client:
            try:
                self._redis_client.delete(key)
            except Exception:
                pass
        self._memory_cache.pop(key, None)

    # PIN security and account lockout
    def record_failed_pin(self, user_id: str) -> int:
        attempts = self._pin_attempts.get(user_id, 0) + 1
        self._pin_attempts[user_id] = attempts
        if attempts >= settings.MAX_PIN_ATTEMPTS:
            self._locked_users[user_id] = time.time() + 900  # 15 min lock
        return attempts

    def reset_failed_pin(self, user_id: str) -> None:
        self._pin_attempts.pop(user_id, None)

    def is_user_locked(self, user_id: str) -> bool:
        if user_id in self._locked_users:
            if time.time() < self._locked_users[user_id]:
                return True
            else:
                del self._locked_users[user_id]
                self.reset_failed_pin(user_id)
        return False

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

# Global Singleton
cache_manager = HybridCacheManager()
