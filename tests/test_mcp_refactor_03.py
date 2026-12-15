"""Tests for 03_MCP_TOOLS_REFACTOR.md: call counter and removed tools/actions."""
import asyncio
from app.services.universal_crm_driver import reset_crm_call_counter, get_crm_call_counts
from app.mcp.registry import TOOL_DISPATCH_MAP


def test_crm_call_counter_resets_cleanly():
    reset_crm_call_counter()
    assert get_crm_call_counts() == {}


def test_marketing_send_notification_removed():
    assert "marketing_send_notification" not in TOOL_DISPATCH_MAP


def test_topup_action_removed():
    fn = TOOL_DISPATCH_MAP["member_manage_account"]
    res = asyncio.run(fn({"action": "topup", "user_id": "123"}))
    assert res.get("status") == "error"
    assert "removed" in res.get("message", "").lower() or "unknown" in res.get("message", "").lower()


def test_member_read_profile_rejects_referral_code():
    fn = TOOL_DISPATCH_MAP["member_read_profile"]
    res = asyncio.run(fn(user_id="REF12345"))
    assert res.get("status") == "error"
    assert "referral" in res.get("message", "").lower()


def test_member_read_profile_basic_makes_single_crm_call(monkeypatch):
    from unittest.mock import AsyncMock, MagicMock
    from app.services.tenant_manager import tenant_manager

    calls = []

    async def fake_call_and_map(endpoint_key, **kwargs):
        calls.append(endpoint_key)
        return {"fullname": "Test User", "contact": "60123456789", "state": "KL"}

    fake_driver = MagicMock()
    fake_driver.call_and_map = AsyncMock(side_effect=fake_call_and_map)
    monkeypatch.setattr(tenant_manager, "get_driver", lambda *a, **kw: fake_driver)
    monkeypatch.setattr("app.mcp.domains.member_profile.resolve_user_id", AsyncMock(return_value="999"))

    fn = TOOL_DISPATCH_MAP["member_read_profile"]
    res = asyncio.run(fn(user_id="60123456789", fields=["basic"]))
    assert res["status"] == "success"
    assert res["fullname"] == "Test User"
    assert calls == ["member_profile"]
    assert "qr_url" not in res
    assert "referral_code" not in res
