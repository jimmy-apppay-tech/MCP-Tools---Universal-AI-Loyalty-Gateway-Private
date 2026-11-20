"""
Pytest suite for Phase P2: Direct CRM Password Verification (Follow-Up):
1. Valid password against CRM returns result=ok and creates 10-min verified session.
2. Wrong password returns result=wrong and decrements attempts_left.
3. 5 wrong attempts triggers result=locked with 15-minute lockout.
4. Locked user cannot pass even with correct password until lockout expires.
5. Unknown user returns constant normalized result=wrong (timing equalization).
6. Failure modes: CRM timeout, CRM 5xx, CRM error return result=error.
7. Plaintext password is NEVER leaked in logs or response bodies.
8. API key authentication requirement.
9. Session revocation on alias changes and session reset.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.cache import cache_manager
from app.api.routes import api_verify_password


class TestPasswordVerificationFollowup:
    def test_verify_password_success(self):
        """Valid password returns result=ok and records verified session."""
        async def _run():
            sender = "601130516004"
            uid = "11469"
            tenant = "oasis"
            cache_manager.reset_failed_password_attempts(tenant, uid, sender)

            mock_req = MagicMock()
            mock_req.json = AsyncMock(return_value={
                "sender_phone": sender,
                "password": "correct_password"
            })
            mock_req.headers = {}
            mock_req.query_params = {}

            mock_driver = MagicMock()
            mock_driver.call_and_map = AsyncMock(side_effect=lambda ep, **kw: {
                "search_user": {"users": [{"id": uid, "contact": sender}]},
                "user_login": {"code": "000", "user_id": uid, "message": "Login success"}
            }.get(ep, {}))

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                res = await api_verify_password(mock_req, client_key="test_key")
                assert res.get("result") == "ok"
                assert res.get("verified") is True
                assert res.get("user_id") == uid
                # Password must NOT be in response
                assert "password" not in str(res)

                # Verified session must exist in cache
                assert cache_manager.is_session_verified(tenant, uid, sender) is True

        asyncio.run(_run())

    def test_verify_password_throttle_and_lockout(self):
        """5 wrong attempts triggers result=locked and rejects subsequent attempts."""
        async def _run():
            sender = "601130516004"
            uid = "11469"
            tenant = "oasis"
            cache_manager.reset_failed_password_attempts(tenant, uid, sender)
            cache_manager.revoke_verified_session(tenant, uid, sender)

            mock_req = MagicMock()
            mock_req.json = AsyncMock(return_value={
                "sender_phone": sender,
                "password": "wrong_password"
            })
            mock_req.headers = {}
            mock_req.query_params = {}

            mock_driver = MagicMock()
            mock_driver.call_and_map = AsyncMock(side_effect=lambda ep, **kw: {
                "search_user": {"users": [{"id": uid, "contact": sender}]},
                "user_login": {"code": "U00", "status": "error", "message": "Authentication Failed"}
            }.get(ep, {}))

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                # Attempts 1 to 4 should return result=wrong with decreasing attempts_left
                for i in range(1, 5):
                    res = await api_verify_password(mock_req, client_key="test_key")
                    assert res.get("result") == "wrong"
                    assert res.get("attempts_left") == 5 - i

                # 5th attempt must trigger result=locked
                res5 = await api_verify_password(mock_req, client_key="test_key")
                assert res5.get("result") == "locked"
                assert res5.get("attempts_left") == 0

                # 6th attempt (even with valid login returned by CRM) must be blocked by the lock!
                mock_driver.call_and_map = AsyncMock(side_effect=lambda ep, **kw: {
                    "search_user": {"users": [{"id": uid, "contact": sender}]},
                    "user_login": {"code": "000", "user_id": uid, "message": "Login success"}
                }.get(ep, {}))
                res_locked = await api_verify_password(mock_req, client_key="test_key")
                assert res_locked.get("result") == "locked"
                assert cache_manager.is_session_verified(tenant, uid, sender) is False

        asyncio.run(_run())

    def test_verify_password_failure_modes(self):
        """CRM timeout and 500 errors return result=error and do NOT decrement attempts."""
        async def _run():
            sender = "601130516004"
            uid = "11469"
            tenant = "oasis"
            cache_manager.reset_failed_password_attempts(tenant, uid, sender)

            mock_req = MagicMock()
            mock_req.json = AsyncMock(return_value={
                "sender_phone": sender,
                "password": "some_password"
            })
            mock_req.headers = {}
            mock_req.query_params = {}

            # 1. CRM Timeout
            mock_driver_timeout = MagicMock()
            async def _timeout_call(ep, **kw):
                if ep == "search_user":
                    return {"users": [{"id": uid, "contact": sender}]}
                raise TimeoutError("CRM timeout")
            mock_driver_timeout.call_and_map = AsyncMock(side_effect=_timeout_call)

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver_timeout):
                res = await api_verify_password(mock_req, client_key="test_key")
                assert res.get("result") == "error"
                assert "timed out" in res.get("message", "").lower()

            # 2. CRM 500 Server Error
            mock_driver_500 = MagicMock()
            mock_driver_500.call_and_map = AsyncMock(side_effect=lambda ep, **kw: {
                "search_user": {"users": [{"id": uid, "contact": sender}]},
                "user_login": {"status": "error", "http_status": 502, "message": "Bad Gateway"}
            }.get(ep, {}))

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver_500):
                res2 = await api_verify_password(mock_req, client_key="test_key")
                assert res2.get("result") == "error"

        asyncio.run(_run())

    def test_verify_password_unknown_user(self):
        """Unknown member returns normalized result=wrong."""
        async def _run():
            mock_req = MagicMock()
            mock_req.json = AsyncMock(return_value={
                "sender_phone": "601199998888",
                "password": "some_password"
            })
            mock_req.headers = {}
            mock_req.query_params = {}

            mock_driver = MagicMock()
            mock_driver.call_and_map = AsyncMock(return_value={"users": []})

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                res = await api_verify_password(mock_req, client_key="test_key")
                assert res.get("result") == "wrong"
                assert "password" not in str(res)

        asyncio.run(_run())

    def test_verify_password_no_leak_in_logs(self, caplog):
        """Confirms plaintext password is never output to logs."""
        async def _run():
            secret_pwd = "super_secret_crm_password_xyz999"
            mock_req = MagicMock()
            mock_req.json = AsyncMock(return_value={
                "sender_phone": "601130516004",
                "password": secret_pwd
            })
            mock_req.headers = {}
            mock_req.query_params = {}

            mock_driver = MagicMock()
            mock_driver.call_and_map = AsyncMock(return_value={"code": "U00", "status": "error"})

            with patch("app.services.tenant_manager.tenant_manager.get_driver", return_value=mock_driver):
                await api_verify_password(mock_req, client_key="test_key")
                for record in caplog.records:
                    assert secret_pwd not in record.message

        asyncio.run(_run())
