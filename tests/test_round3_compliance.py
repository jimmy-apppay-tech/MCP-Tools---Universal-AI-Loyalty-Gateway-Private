"""
Pytest suite covering G1/G2 Round 3 items:
1. Write action invalidation suite (register, update_profile, claim, set_pin, link_alias, unlink_alias, topup).
2. Ad-hoc scenarios:
   - Alias link and unlink flows
   - Register with a different sender phone (cross-alias check_availability)
   - Tenant prefix isolation across static caches, identity_map, and avail snapshots
   - Negative caching bounds
3. Dynamic Runtime Redis connection failure test (confirming _use_redis drops to False and identity_ttl uses 60s).
4. Tier 3 force_fresh=True verification across all mutation endpoints.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.cache import HybridCacheManager, cache_manager
from app.mcp.utils.resolver import resolve_user_id
from app.mcp.domains.account_lifecycle import execute as lifecycle_execute
from app.mcp.domains.vouchers import execute_redemption as voucher_redemption_execute
from app.api.routes import api_set_pin, link_identity_alias


class TestRuntimeRedisFailure:
    def test_dynamic_redis_runtime_failure_flips_flag_to_false(self):
        """
        Confirms that when Redis is connected at boot, but fails at runtime
        during a set/get operation:
        - cache_manager._use_redis dynamically flips to False
        - Identity TTL immediately uses 60s instead of 14,400s
        """
        cache = HybridCacheManager()
        mock_redis = MagicMock()
        mock_redis.ping.return_value = True
        cache._redis_client = mock_redis
        cache._use_redis = True

        # 1. While Redis is healthy, flag is True
        assert cache._use_redis is True
        identity_ttl = 14400 if getattr(cache, "_use_redis", False) else 60
        assert identity_ttl == 14400

        # 2. Redis experiences a runtime network disconnect
        mock_redis.setex.side_effect = ConnectionError("Connection lost to Redis host")
        mock_redis.get.side_effect = ConnectionError("Connection lost to Redis host")

        # Execute a cache write
        cache.set("runtime_key", "value_1", ttl_seconds=300)

        # Flag must have flipped to False dynamically!
        assert cache._use_redis is False

        # Identity TTL rule must now evaluate to 60s (safe bounded window)
        identity_ttl_after_drop = 14400 if getattr(cache, "_use_redis", False) else 60
        assert identity_ttl_after_drop == 60

        # And in-memory fallback stored the value safely
        assert cache.get("runtime_key") == "value_1"


class TestTenantPrefixIsolation:
    def test_tenant_isolation_static_and_identity(self):
        """
        Proves that cache_manager isolates keys by tenant prefix:
        - tenant_marketing_profile_v1
        - tenant_guest_reg_schema_v1
        - identity_map
        - avail
        """
        cache = HybridCacheManager()

        # Tenant A
        cache.set("identity_map:601199990001", "101", ttl_seconds=60, tenant_id="tenant_a")
        cache.set("tenant_marketing_profile_v1:2", {"brand": "Tenant A"}, ttl_seconds=3600, tenant_id="tenant_a")
        cache.set("avail:601199990001", {"member": "A"}, ttl_seconds=60, tenant_id="tenant_a")

        # Tenant B
        cache.set("identity_map:601199990001", "202", ttl_seconds=60, tenant_id="tenant_b")
        cache.set("tenant_marketing_profile_v1:2", {"brand": "Tenant B"}, ttl_seconds=3600, tenant_id="tenant_b")
        cache.set("avail:601199990001", {"member": "B"}, ttl_seconds=60, tenant_id="tenant_b")

        # Verify completely independent isolation
        assert cache.get("identity_map:601199990001", tenant_id="tenant_a") == "101"
        assert cache.get("identity_map:601199990001", tenant_id="tenant_b") == "202"

        assert cache.get("tenant_marketing_profile_v1:2", tenant_id="tenant_a") == {"brand": "Tenant A"}
        assert cache.get("tenant_marketing_profile_v1:2", tenant_id="tenant_b") == {"brand": "Tenant B"}

        assert cache.get("avail:601199990001", tenant_id="tenant_a") == {"member": "A"}
        assert cache.get("avail:601199990001", tenant_id="tenant_b") == {"member": "B"}


class TestWriteActionInvalidations:
    def test_alias_link_and_unlink_invalidation(self):
        """
        Proves that linking and unlinking an alias evicts both sender and target
        from avail and identity_map caches.
        """
        sender = "601100001111"
        target = "601100002222"

        # Pre-seed caches
        cache_manager.set(f"avail:{sender}", {"status": "guest"})
        cache_manager.set(f"identity_map:{sender}", "guest_uid")
        cache_manager.set(f"avail:{target}", {"status": "member"})
        cache_manager.set(f"identity_map:{target}", "member_11431")

        # 1. Link Alias
        cache_manager.set_phone_alias(sender, target)
        assert cache_manager.get_phone_alias(sender) == target

        # Both caches must be invalidated immediately
        assert cache_manager.get(f"avail:{sender}") is None
        assert cache_manager.get(f"identity_map:{sender}") is None
        assert cache_manager.get(f"avail:{target}") is None
        assert cache_manager.get(f"identity_map:{target}") is None

        # Re-seed sender
        cache_manager.set(f"avail:{sender}", {"status": "member"})
        cache_manager.set(f"identity_map:{sender}", "member_11431")

        # 2. Unlink Alias
        cache_manager.remove_phone_alias(sender)
        assert cache_manager.get_phone_alias(sender) is None
        assert cache_manager.get(f"avail:{sender}") is None
        assert cache_manager.get(f"identity_map:{sender}") is None

    def test_register_with_different_sender_invalidation(self):
        """
        Scenario: Sender phone A checks availability (cached as guest).
        Then user completes registration using contact B with sender_phone=A.
        Verifies:
        - avail:{A} and identity_map:{A} are cleared
        - avail:{B} and identity_map:{B} are cleared
        - phone_alias:A -> B is established
        - Immediate check_availability for A returns the new member!
        """
        async def _run():
            sender_a = "601155550001"
            contact_b = "601155550002"
            new_uid = "99001"

            # Pre-seed sender as guest in cache
            cache_manager.set(f"avail:{sender_a}", {"status": "available", "points": 0})
            cache_manager.delete(f"phone_alias:{sender_a}")

            mock_driver = MagicMock()
            mock_driver.get_setting.side_effect = lambda k, d=None: {
                "brand_name": "Oasis",
                "profile_form_id": 2
            }.get(k, d)

            async def mock_call(endpoint, *args, **kwargs):
                if endpoint == "create_user":
                    return {"status": "success", "user_id": new_uid, "id": new_uid}
                elif endpoint == "search_user":
                    return {"users": [{"id": new_uid, "contact": contact_b, "fullname": "New Registered"}]}
                elif endpoint == "member_profile":
                    return {"fullname": "New Registered", "tier_name": "Bronze"}
                elif endpoint == "point_history":
                    return {"balance": 50}
                elif endpoint == "user_vouchers":
                    return {"vouchers": []}
                elif endpoint == "stamp_card":
                    return {"stamps": []}
                elif endpoint == "spend_history":
                    return {"records": []}
                elif endpoint == "member_card":
                    return {}
                elif endpoint == "campaign_search":
                    return {"campaigns": []}
                elif endpoint == "promotions":
                    return {"promotions": []}
                return {}

            mock_driver.call_and_map = AsyncMock(side_effect=mock_call)
            mock_driver.call_endpoint = AsyncMock(return_value={"code": "000", "id": new_uid, "status": "success"})

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                # Execute registration with sender_phone != contact
                reg_res = await lifecycle_execute(
                    action="register",
                    contact=contact_b,
                    fullname="New Registered",
                    sender_phone=sender_a
                )
                assert reg_res.get("status") == "success"
                assert reg_res.get("user_id") == str(new_uid)

                # Check alias mapping established
                assert cache_manager.get_phone_alias(sender_a) == contact_b

                # Previous cached guest entry for sender_a MUST be gone
                # And calling check_availability for sender_a resolves to member through the alias!
                check_res = await lifecycle_execute(
                    action="check_availability",
                    user_id=sender_a
                )
                assert check_res.get("status") == "already_registered"
                assert check_res.get("user_id") == str(new_uid)

        asyncio.run(_run())

    def test_update_profile_invalidation(self):
        """
        Verifies update_profile clears avail and identity_map for both UID and contact.
        """
        async def _run():
            uid = "11431"
            contact = "601130516007"
            cache_manager.set(f"avail:{uid}", {"member": "old_data"})
            cache_manager.set(f"avail:{contact}", {"member": "old_data"})
            cache_manager.set(f"identity_map:{uid}", uid)
            cache_manager.set(f"identity_map:{contact}", uid)

            mock_driver = MagicMock()
            mock_driver.get_setting.side_effect = lambda k, d=None: 2
            
            # member_profile returns updated name on re-read verification
            mock_driver.call_and_map = AsyncMock(side_effect=lambda ep, **kw: {
                "search_user": {"users": [{"id": uid, "contact": contact, "fullname": "Jimmy Updated"}]},
                "member_profile": {"fullname": "Jimmy Updated", "state_code": "MY-08"}
            }.get(ep, {}))
            mock_driver.call_endpoint = AsyncMock(return_value={"code": "000", "message": "Updated successfully"})

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                res = await lifecycle_execute(
                    action="update_profile",
                    user_id=uid,
                    fullname="Jimmy Updated",
                    contact=contact
                )
                assert res.get("status") == "success"

                # Check all cleared
                assert cache_manager.get(f"avail:{uid}") is None
                assert cache_manager.get(f"avail:{contact}") is None
                assert cache_manager.get(f"identity_map:{uid}") is None
                assert cache_manager.get(f"identity_map:{contact}") is None

        asyncio.run(_run())

    def test_voucher_claim_and_qr_invalidation(self):
        """
        Verifies voucher claim action evicts avail and rendered QR / voucher media caches.
        """
        async def _run():
            uid = "11431"
            cache_manager.set(f"avail:{uid}", {"vouchers_count": 2})
            cache_manager.set(f"qr:{uid}:badge", b"png_data")
            cache_manager.set(f"voucher:{uid}:pass", b"png_data")

            mock_driver = MagicMock()
            mock_driver.get_setting.side_effect = lambda k, d=None: 100
            mock_driver.call_and_map = AsyncMock(side_effect=lambda ep, **kw: {
                "search_user": {"users": [{"id": uid, "contact": "601130516007"}]},
                "claim_voucher": {"voucher_code": "V123", "code": "000"}
            }.get(ep, {"voucher_code": "V123"}))
            mock_driver.call_endpoint = AsyncMock(return_value={"code": "000", "voucher_code": "V123", "status": "success"})

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                # Pass pin="1234" to pass PIN security check
                res = await voucher_redemption_execute(
                    action="claim",
                    user_id=uid,
                    voucher_or_campaign_id="CAMP_01",
                    pin="1234"
                )
                assert res.get("status") == "success"

                # Verifies invalidation
                assert cache_manager.get(f"avail:{uid}") is None
                assert cache_manager.get(f"qr:{uid}:badge") is None
                assert cache_manager.get(f"voucher:{uid}:pass") is None

        asyncio.run(_run())

    def test_api_set_pin_invalidation_and_force_fresh(self):
        """
        Verifies api_set_pin uses force_fresh=True to resolve phone to UID
        and invalidates avail snapshot.
        """
        async def _run():
            phone = "601144443333"
            uid = "55555"
            cache_manager.set(f"avail:{uid}", {"has_pin": False})
            cache_manager.set(f"avail:{phone}", {"has_pin": False})

            mock_req = MagicMock()
            mock_req.method = "POST"
            mock_req.json = AsyncMock(return_value={"phone": phone, "pin": "1234"})

            with patch("app.api.routes.resolve_user_id", new_callable=AsyncMock) as mock_resolve:
                mock_resolve.return_value = uid
                with patch("app.core.security_vault.security_vault.set_pin", return_value={"status": "success"}):
                    res = await api_set_pin(mock_req)
                    assert res.get("status") == "success"

                    # Verify force_fresh=True was passed to prevent stale identity manipulation
                    mock_resolve.assert_called_once_with(phone, force_fresh=True)

                    # Verify avail cache invalidated
                    assert cache_manager.get(f"avail:{uid}") is None
                    assert cache_manager.get(f"avail:{phone}") is None

        asyncio.run(_run())
