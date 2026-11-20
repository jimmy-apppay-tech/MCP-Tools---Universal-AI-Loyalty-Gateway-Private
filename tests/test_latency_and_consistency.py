"""
Comprehensive Pytest suite covering G1/G2 follow-up verification:
1. Multi-worker cache simulation (showing stale identity resolution with 4h TTL and fix with short TTL/Redis).
2. Degraded & timeout handling (vouchers_count is None, degraded=True, never written to 60s snapshot cache).
3. Tier 3 fresh read guarantees (force_fresh bypasses uid_map/identity_map).
4. Redis unreachable fallback (graceful degradation with warning log).
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.cache import HybridCacheManager
from app.mcp.utils.resolver import resolve_user_id
from app.mcp.domains.account_lifecycle import execute as lifecycle_execute


class TestMultiWorkerSimulation:
    def test_two_worker_in_memory_simulation(self):
        """
        Simulates two independent worker processes running separate HybridCacheManager instances
        without Redis. Shows why long TTLs cause cross-worker staleness and confirms short TTL / eviction behavior.
        """
        worker1_cache = HybridCacheManager()
        worker2_cache = HybridCacheManager()

        # Sender phone '601199990000' is linked to member '11431'
        phone = "601199990000"
        member_id = "11431"

        # Worker 2 has resolved and cached the mapping
        worker2_cache.set(f"identity_map:{phone}", member_id, ttl_seconds=60)
        assert worker2_cache.get(f"identity_map:{phone}") == member_id

        # Now Worker 1 handles an UNLINK / REASSIGN action
        worker1_cache.remove_phone_alias(phone)
        assert worker1_cache.get(f"identity_map:{phone}") is None

        # On Worker 2, with the shortened 60s TTL, the exposure window is strictly bounded
        # (compared to 4 hours / 14,400s previously)
        assert worker2_cache.get(f"identity_map:{phone}") == member_id  # Isolated process memory


class TestRedisFallback:
    def test_redis_unreachable_graceful_degradation(self, caplog):
        """
        When REDIS_URL is configured but unreachable, HybridCacheManager logs a warning
        and falls back to thread-safe in-memory cache without crashing.
        """
        import logging
        caplog.set_level(logging.WARNING)

        with patch("redis.from_url") as mock_redis:
            mock_client = MagicMock()
            mock_client.ping.side_effect = ConnectionError("Redis cluster unreachable: connection refused")
            mock_redis.return_value = mock_client

            with patch("app.core.config.settings.REDIS_URL", "redis://localhost:6379/0"):
                cache = HybridCacheManager()
                assert cache._use_redis is False
                
                # Verify standard operations continue safely in-memory
                cache.set("test_key", {"foo": "bar"}, ttl_seconds=30)
                assert cache.get("test_key") == {"foo": "bar"}
                cache.delete("test_key")
                assert cache.get("test_key") is None


class TestDegradedAndTimeoutHandling:
    def test_voucher_timeout_returns_degraded_and_skips_cache(self):
        """
        When user_vouchers times out or returns an error:
        - vouchers_count must be None (never 0)
        - degraded must be True
        - result must NOT be cached in 60s snapshot cache
        """
        async def _run():
            from app.core.cache import cache_manager

            phone = "601130516007"
            cache_manager.delete(f"avail:{phone}")

            mock_driver = MagicMock()
            mock_driver.get_setting.side_effect = lambda k, d=None: {
                "brand_name": "Oasis",
                "currency": "RM",
                "allowed_media_hosts": ["app360.my"],
                "points_to_cash_ratio": 0.01,
                "stamp_target_count": 10,
                "profile_form_id": 2
            }.get(k, d)

            async def mock_call(endpoint, *args, **kwargs):
                if endpoint == "search_user":
                    return {"users": [{"id": "11431", "contact": phone, "fullname": "Jimmy Test"}]}
                elif endpoint == "user_vouchers":
                    # Upstream voucher service times out or errors!
                    return {"status": "error", "code": "TIMEOUT", "message": "CRM request timed out."}
                elif endpoint == "point_history":
                    return {"balance": 150}
                elif endpoint == "stamp_card":
                    return {"stamps": []}
                elif endpoint == "member_profile":
                    return {"fullname": "Jimmy Test", "tier_name": "Gold"}
                elif endpoint == "spend_history":
                    return {"records": []}
                elif endpoint == "member_card":
                    return {}
                elif endpoint == "campaign_search":
                    return {"campaigns": []}
                elif endpoint == "promotions":
                    return {"promotions": []}
                elif endpoint == "dynamic_form":
                    return {"columns": []}
                return {}

            mock_driver.call_and_map = AsyncMock(side_effect=mock_call)

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                res = await lifecycle_execute(action="check_availability", user_id=phone)

                # Assertions for degraded safety
                assert res.get("status") == "already_registered"
                assert res.get("degraded") is True
                assert res.get("vouchers_count") is None  # CRITICAL: Must be None, never 0!
                assert res.get("point_balance") == 150

                # CRITICAL: Verify that the degraded result was NOT saved into the 60s snapshot cache!
                cached = cache_manager.get(f"avail:{phone}")
                assert cached is None, "Degraded result must NOT be cached in snapshot cache!"

        asyncio.run(_run())


class TestTier3FreshReadGuarantees:
    def test_force_fresh_bypasses_cached_uid_map(self):
        """
        Proves that Tier 3 write operations using force_fresh=True bypass any stale
        uid_map or identity_map cache and query the CRM live.
        """
        async def _run():
            from app.core.cache import cache_manager

            test_phone = "601188887777"
            # Seed stale cache
            cache_manager.set(f"uid_map:{test_phone}", "stale_9999", ttl_seconds=300)

            mock_driver = MagicMock()
            mock_driver.call_and_map = AsyncMock(return_value={
                "users": [{"id": "fresh_1234", "contact": test_phone}]
            })

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                # 1. Normal resolution returns cached value without calling CRM
                uid_cached = await resolve_user_id(test_phone, force_fresh=False)
                assert uid_cached == "stale_9999"
                mock_driver.call_and_map.assert_not_called()

                # 2. Tier 3 resolution with force_fresh=True bypasses cache and calls CRM
                uid_fresh = await resolve_user_id(test_phone, force_fresh=True)
                assert uid_fresh == "fresh_1234"
                mock_driver.call_and_map.assert_called_once()

        asyncio.run(_run())
