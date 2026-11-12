"""
Domain Module: Member Profile, Digital Pass & Real-Time Balance (Tool #1)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
"""

import urllib.parse
from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id

SCHEMA = {
    "name": "member_get_profile",
    "description": "Unified Member Profile & Wallet Status. Returns full member identity, tier, real-time points balance, cash rebate equivalent, official CRM QR scanner code, referral code, physical card status, active vouchers count, and wallet balance.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Member CRM User ID, mobile phone number (e.g. 601130516004), or referral code"
            }
        },
        "required": ["user_id"]
    }
}

async def execute(user_id: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    if not user_id:
        return {
            "status": "error",
            "message": "user_id is required to fetch member profile."
        }
    actual_uid = await resolve_user_id(user_id)
    if not actual_uid:
        return {
            "status": "not_found",
            "is_registered": False,
            "message": f"Member with phone/identifier '{user_id}' is not registered yet in CRM."
        }

    driver = tenant_manager.get_driver()
    profile_data = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
    if not profile_data or profile_data.get("status") == "error":
        return {
            "status": "not_found",
            "is_registered": False,
            "message": f"Member with identifier '{user_id}' (ID: {actual_uid}) not found in CRM."
        }

    # Fetch optional card information dynamically
    card_data = await driver.call_and_map("member_card", path_params={"user_id": actual_uid})
    raw_cards = card_data.get("cards", []) if isinstance(card_data, dict) else []
    # Support both list directly or paginated dict structure
    if isinstance(raw_cards, dict):
        cards_list = raw_cards.get("data", [])
    elif isinstance(raw_cards, list):
        cards_list = raw_cards
    else:
        cards_list = []

    # Fetch real-time active vouchers dynamically
    vouchers_res = await driver.call_and_map("user_vouchers", path_params={"user_id": actual_uid})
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
                    "expires_at": v.get("expires_at") or v.get("expire_at") or "2026-12-31"
                })

    # Fetch live points balance from point_history endpoint (or user profile)
    points = 0
    try:
        point_data = await driver.call_and_map("point_history", path_params={"user_id": actual_uid})
        if isinstance(point_data, dict) and "balance" in point_data:
            points = int(point_data.get("balance") or 0)
        else:
            points = int(profile_data.get("point_balance") or 0)
    except Exception:
        points = int(profile_data.get("point_balance") or 0)

    currency = driver.get_setting("currency", "RM")
    rebate_ratio = float(driver.get_setting("points_to_cash_ratio", 0.01))
    rebate = round(float(points) * rebate_ratio, 2)
    wallet_cash_balance = float(profile_data.get("balance") or 0.0)

    # QR Code Token Generation: prioritize official CRM qr_code, otherwise build dynamic pass token
    ref_code = profile_data.get("referral_code") or "MEMBER"
    prefix = driver.get_setting("qr_code_prefix", "MEMBER-")
    crm_qr = profile_data.get("qr_code") or f"{prefix}{ref_code}-{actual_uid}"
    encoded_data = urllib.parse.quote(str(crm_qr), safe="")
    # Universal Branded Pass Card URL
    qr_image_url = f"/api/member_qr/{actual_uid}.png"

    # Real physical card check: strictly bound to actual cards assigned in CRM
    active_physical_cards = [c for c in cards_list if isinstance(c, dict) and c.get("status") == "active"]
    
    if active_physical_cards:
        primary_card = active_physical_cards[0]
        has_physical_card = True
        card_number = primary_card.get("number") or primary_card.get("card_number") or ""
        card_status = primary_card.get("status") or "active"
        card_expiry = primary_card.get("expiry") or primary_card.get("expire_at") or primary_card.get("card_expiry")
        membership_validity = f"Card expires on {card_expiry}" if card_expiry else "Lifetime"
    else:
        has_physical_card = False
        card_number = None
        card_status = "No Card Assigned"
        card_expiry = None
        membership_validity = "Lifetime (Digital Member)"

    # Visual Stamp Card endpoint for this member
    stamp_card_url = f"/api/stamp_card/{actual_uid}.png"

    return {
        "status": "success",
        "brand_name": driver.get_setting("brand_name", "Loyalty"),
        "user_id": str(actual_uid),
        "fullname": profile_data.get("fullname") or "Valued Member",
        "contact": profile_data.get("contact") or "",
        "state": profile_data.get("state_code") or profile_data.get("first_name") or "",
        "birthday": profile_data.get("birthday") or "",
        "account_status": profile_data.get("status") or "active",
        "membership_tier": profile_data.get("tier_name") or "Standard",
        "card_status": card_status,
        "card_expiry": card_expiry or "No Expiry",
        "membership_validity": membership_validity,
        "registered_date": profile_data.get("registered_date") or "",
        "has_physical_card": has_physical_card,
        "card_number": card_number,
        "referral_code": profile_data.get("referral_code") or "",
        "point_balance": points,
        "cash_rebate_value": f"{currency} {rebate:.2f}",
        "wallet_stored_cash": f"{currency} {wallet_cash_balance:.2f}",
        "vouchers_count": len(active_vouchers),
        "active_vouchers": active_vouchers,
        "points_expiring_soon": 0,
        "crm_raw_qr_url": profile_data.get("qr_code"),
        "qr_scanner_token": qr_image_url,
        "stamp_card_url": stamp_card_url
    }
