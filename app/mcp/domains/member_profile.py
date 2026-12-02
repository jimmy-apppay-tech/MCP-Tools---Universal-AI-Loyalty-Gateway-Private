"""
Domain Module: Member Profile, Digital Pass & Real-Time Balance (Tool #1)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
"""

import asyncio
import urllib.parse
from typing import Dict, Any, Optional, List
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id

ALL_FIELD_GROUPS = {"basic", "tier", "wallet", "points", "vouchers", "stamps", "card", "qr", "referral"}

SCHEMA = {
    "name": "member_profile",
    "description": "Unified Member Profile & Wallet Status. Pass 'fields' to fetch only required info (basic, tier, wallet, points, vouchers, stamps, card, qr, referral).",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Member CRM User ID or mobile phone number (e.g. 601130516004)"
            },
            "fields": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["basic", "tier", "wallet", "points", "vouchers", "stamps", "card", "qr", "referral"]
                },
                "description": "Optional list of field groups to fetch. Omit for full profile."
            }
        },
        "required": ["user_id"]
    }
}


async def execute(user_id: Optional[str] = None, fields: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
    if not user_id:
        return {"status": "error", "message": "user_id is required to fetch member profile."}

    actual_uid = await resolve_user_id(user_id)
    if not actual_uid:
        return {
            "status": "not_found",
            "is_registered": False,
            "message": f"Member with phone/identifier '{user_id}' is not registered yet in CRM."
        }

    driver = tenant_manager.get_driver()
    requested = {str(f).strip().lower() for f in fields if str(f).strip()} if fields else None
    want_all = not requested

    need_profile = want_all or bool(requested & {"basic", "tier", "wallet", "qr", "referral"})
    need_card = want_all or ("card" in requested)
    need_vouchers = want_all or ("vouchers" in requested)
    need_points = want_all or ("points" in requested)
    need_stamps = bool(requested and "stamps" in requested)

    async def _noop():
        return None

    profile_data, card_data, vouchers_res, point_data, stamp_data = await asyncio.gather(
        driver.call_and_map("member_profile", path_params={"user_id": actual_uid}) if need_profile else _noop(),
        driver.call_and_map("member_card", path_params={"user_id": actual_uid}) if need_card else _noop(),
        driver.call_and_map("user_vouchers", path_params={"user_id": actual_uid}) if need_vouchers else _noop(),
        driver.call_and_map("point_history", path_params={"user_id": actual_uid}) if need_points else _noop(),
        driver.call_and_map("stamp_card", path_params={"user_id": actual_uid}) if need_stamps else _noop(),
        return_exceptions=True,
    )

    if need_profile and (not isinstance(profile_data, dict) or profile_data.get("status") == "error"):
        return {
            "status": "not_found",
            "is_registered": False,
            "message": f"Member with identifier '{user_id}' (ID: {actual_uid}) not found in CRM."
        }
    if not isinstance(profile_data, dict):
        profile_data = {}

    result: Dict[str, Any] = {
        "status": "success",
        "brand_name": driver.get_setting("brand_name", "Loyalty"),
        "user_id": str(actual_uid),
    }

    if want_all or "basic" in requested:
        result.update({
            "fullname": profile_data.get("fullname") or None,
            "contact": profile_data.get("contact") or "",
            "state": profile_data.get("state_code") or profile_data.get("first_name") or "",
            "birthday": profile_data.get("birthday") or "",
            "account_status": profile_data.get("status") or "active",
            "registered_date": profile_data.get("registered_date") or "",
        })

    if want_all or "tier" in requested:
        result["membership_tier"] = profile_data.get("tier_name") or None

    if want_all or "wallet" in requested:
        currency = driver.get_setting("currency", "RM")
        wallet_cash_balance = float(profile_data.get("balance") or 0.0)
        result["wallet_stored_cash"] = f"{currency} {wallet_cash_balance:.2f}"

    if want_all or "referral" in requested:
        result["referral_code"] = profile_data.get("referral_code") or ""

    if want_all or "points" in requested:
        if isinstance(point_data, dict) and "balance" in point_data:
            result["point_balance"] = int(point_data.get("balance") or 0)
        elif "point_balance" in profile_data:
            result["point_balance"] = int(profile_data.get("point_balance") or 0)
        else:
            result["point_balance"] = None
            result["degraded"] = True

    if want_all or "vouchers" in requested:
        raw_vouchers = vouchers_res.get("records", []) if isinstance(vouchers_res, dict) else []
        if not isinstance(raw_vouchers, list):
            raw_vouchers = []
        active_vouchers = []
        for v in raw_vouchers:
            if isinstance(v, dict):
                if str(v.get("type") or "").strip().lower() == "stamp":
                    continue
                st = str(v.get("status") or "active").lower()
                if st in ("active", "valid", "available"):
                    active_vouchers.append({
                        "id": v.get("id"),
                        "title": v.get("title") or v.get("name") or "Reward Voucher",
                        "code": v.get("code") or f"VCH-{v.get('id')}",
                        "expires_at": v.get("expires_at") or v.get("expire_at")
                    })
        result["vouchers_count"] = len(active_vouchers)
        result["active_vouchers"] = active_vouchers

    if need_stamps:
        if isinstance(stamp_data, dict) and stamp_data.get("status") != "error":
            result["stamp_card"] = stamp_data
        else:
            result["stamp_card"] = None
            result["degraded"] = True

    if want_all or "card" in requested:
        raw_cards = card_data.get("cards", []) if isinstance(card_data, dict) else []
        cards_list = raw_cards.get("data", []) if isinstance(raw_cards, dict) else (raw_cards if isinstance(raw_cards, list) else [])
        active_physical_cards = [c for c in cards_list if isinstance(c, dict) and c.get("status") == "active"]
        if active_physical_cards:
            primary_card = active_physical_cards[0]
            card_expiry = primary_card.get("expiry") or primary_card.get("expire_at") or primary_card.get("card_expiry")
            result.update({
                "has_physical_card": True,
                "card_number": primary_card.get("number") or primary_card.get("card_number") or "",
                "card_status": primary_card.get("status") or "active",
                "card_expiry": card_expiry or "No Expiry",
                "membership_validity": f"Card expires on {card_expiry}" if card_expiry else "Lifetime",
            })
        else:
            result.update({
                "has_physical_card": False,
                "card_number": None,
                "card_status": "No Card Assigned",
                "card_expiry": "No Expiry",
                "membership_validity": "Lifetime (Digital Member)",
            })

    if want_all or "qr" in requested:
        result["crm_raw_qr_url"] = profile_data.get("qr_code")
        result["qr_scanner_token"] = f"/api/member_qr/{actual_uid}.png"
        result["stamp_card_url"] = f"/api/stamp_card/{actual_uid}.png"

    return result
