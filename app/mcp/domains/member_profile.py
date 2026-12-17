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
                        "code": v.get("code") or None,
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
        from app.core.admin_security import sign_media_params
        qr_path = f"/api/v2/member_qr/{actual_uid}.png"
        sc_path = f"/api/v2/stamp_card/{actual_uid}.png"
        qr_sig = sign_media_params(str(actual_uid), tenant_id=driver.tenant_id, media_path=qr_path)
        sc_sig = sign_media_params(str(actual_uid), tenant_id=driver.tenant_id, media_path=sc_path)
        result["crm_raw_qr_url"] = profile_data.get("qr_code")
        result["qr_scanner_token"] = f"{qr_path}?exp={qr_sig['exp']}&sig={qr_sig['sig']}"
        result["stamp_card_url"] = f"{sc_path}?exp={sc_sig['exp']}&sig={sc_sig['sig']}"

    return result


async def execute_read_profile(user_id: str, fields: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
    """Narrowed member profile reader: fetches only the requested field groups in parallel."""
    import asyncio
    from app.core.admin_security import sign_media_params

    raw_uid = str(user_id or "").strip()
    if not raw_uid:
        return {"status": "error", "message": "user_id is required."}
    if raw_uid.upper().startswith("REF"):
        return {"status": "error", "message": "Referral codes are not accepted as user_id."}

    uid = await resolve_user_id(raw_uid)
    if not uid:
        return {"status": "error", "message": f"Member '{raw_uid}' not found in CRM."}

    requested = [str(f).strip().lower() for f in (fields or ["basic"]) if str(f).strip()]
    if not requested:
        requested = ["basic"]
    req_set = set(requested)

    driver = tenant_manager.get_driver()
    tasks: Dict[str, Any] = {}
    if req_set & {"basic", "tier", "wallet", "referral"}:
        tasks["profile"] = driver.call_and_map("member_profile", path_params={"user_id": uid})
    if "points" in req_set:
        tasks["points"] = driver.call_and_map("point_history", path_params={"user_id": uid})
    if "vouchers" in req_set:
        tasks["vouchers"] = driver.call_and_map("user_vouchers", path_params={"user_id": uid})
    if "card" in req_set:
        tasks["card"] = driver.call_and_map("member_card", path_params={"user_id": uid})

    keys = list(tasks.keys())
    results = await asyncio.gather(*tasks.values(), return_exceptions=True) if keys else []
    data_map = dict(zip(keys, results))

    out: Dict[str, Any] = {"status": "success", "user_id": uid}
    degraded = False

    if "profile" in data_map:
        p_res = data_map["profile"]
        if isinstance(p_res, Exception) or not isinstance(p_res, dict) or p_res.get("status") == "error":
            degraded = True
            p_res = {}
        if "basic" in req_set:
            out.update({
                "fullname": p_res.get("fullname"),
                "contact": p_res.get("contact"),
                "state": p_res.get("state"),
                "birthday": p_res.get("birthday"),
                "account_status": p_res.get("account_status"),
                "registered_date": p_res.get("registered_date"),
            })
        if "tier" in req_set:
            out["membership_tier"] = p_res.get("membership_tier")
        if "wallet" in req_set:
            out["wallet_stored_cash"] = p_res.get("wallet_stored_cash")
        if "referral" in req_set:
            out["referral_code"] = p_res.get("referral_code")

    if "points" in req_set:
        pt_res = data_map.get("points")
        if isinstance(pt_res, Exception) or not isinstance(pt_res, dict) or pt_res.get("status") == "error":
            degraded = True
            out["point_balance"] = None
        else:
            out["point_balance"] = pt_res.get("point_balance")

    if "vouchers" in req_set:
        v_res = data_map.get("vouchers")
        if isinstance(v_res, Exception) or not isinstance(v_res, dict) or v_res.get("status") == "error":
            degraded = True
            out["vouchers_count"] = None
            out["active_vouchers"] = None
        else:
            vlist = v_res.get("vouchers") or []
            out["vouchers_count"] = len(vlist)
            out["active_vouchers"] = vlist

    if "card" in req_set:
        c_res = data_map.get("card")
        if isinstance(c_res, Exception) or not isinstance(c_res, dict) or c_res.get("status") == "error":
            degraded = True
            out["has_physical_card"] = None
        else:
            out.update({
                "has_physical_card": bool(c_res.get("card_number")),
                "card_number": c_res.get("card_number"),
                "card_status": c_res.get("card_status"),
                "card_expiry": c_res.get("card_expiry"),
                "membership_validity": c_res.get("membership_validity"),
            })

    if "qr" in req_set:
        qr_path = f"/api/v2/member_qr/{uid}.png"
        sig_params = sign_media_params(str(uid), tenant_id=driver.tenant_id, media_path=qr_path)
        out["qr_url"] = f"{qr_path}?exp={sig_params['exp']}&sig={sig_params['sig']}"

    if degraded:
        out["degraded"] = True
    return out
