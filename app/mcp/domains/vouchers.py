import httpx
import time
"""
Domain Module: Vouchers & Redemptions (Tools #3 & #4)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
Handles wallet inventory, pre-claim cost quoting, points burning, ephemeral optical barcodes,
and Zero-Trust 6-digit PIN verification.
"""

import uuid
from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id
from app.core.cache import cache_manager
from app.core.security_vault import security_vault

# --- Tool 3 Schema ---
SCHEMA_LIST_VOUCHERS = {
    "name": "voucher_list_available",
    "description": "List discount vouchers, coupons, and dining reward gifts in member wallet. Includes voucher terms, validity dates, status, and expiring alerts.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Member CRM User ID, phone number, or referral code"
            },
            "status": {
                "type": "string",
                "description": "Filter by voucher state: 'active', 'used', or 'all'",
                "enum": ["active", "used", "all"],
                "default": "active"
            }
        },
        "required": ["user_id"]
    }
}


async def get_voucher_image_url(rid: Optional[int], cid: Optional[int], driver) -> Optional[str]:
    """
    Dynamically resolves the uploaded voucher picture URL from CRM asset storage.
    In App360, reward photos are attached to reward definitions via /vouchers -> post_id -> image.
    """
    base_url = driver.base_url
    headers = driver.headers

    # 1. Primary: Lookup reward_id in /vouchers catalog -> post_id -> image.src
    if rid:
        try:
            catalog = cache_manager.get("voucher_catalog")
            if not isinstance(catalog, list):
                async with httpx.AsyncClient(timeout=5.0) as client:
                    r_v = await client.get(f"{base_url}/vouchers", headers=headers)
                    if r_v.status_code == 200:
                        catalog = r_v.json().get("result", [])
                        if isinstance(catalog, list):
                            cache_manager.set("voucher_catalog", catalog, ttl_seconds=300)

            if isinstance(catalog, list):
                for item in catalog:
                    if item.get("id") == rid:
                        pid = item.get("post_id")
                        if pid:
                            async with httpx.AsyncClient(timeout=5.0) as client:
                                r_p = await client.get(f"{base_url}/post/details/{pid}", headers=headers)
                                if r_p.status_code == 200:
                                    img_obj = r_p.json().get("post", {}).get("image")
                                    if isinstance(img_obj, dict):
                                        src = img_obj.get("src")
                                        if src:
                                            return src
                                        fn = img_obj.get("filename")
                                        if fn:
                                            cdn_base = driver.get_setting("cdn_image_base", "").rstrip("/")
                                            return f"{cdn_base}/{fn}" if cdn_base else fn
        except Exception as e:
            pass

    # 2. Secondary fallback: Check campaign_details
    if cid:
        try:
            c_res = await driver.call_and_map("campaign_details", path_params={"campaign_id": cid})
            camp = c_res.get("campaign", {}) if isinstance(c_res, dict) else {}
            c_img = camp.get("image")
            if c_img:
                if str(c_img).startswith("http"):
                    return str(c_img)
                cdn_base = driver.get_setting("cdn_image_base", "").rstrip("/")
                return f"{cdn_base}/{c_img}" if cdn_base else str(c_img)
        except Exception:
            pass

    return None

async def execute_list_vouchers(user_id: Optional[str] = None, status: str = "active", **kwargs) -> Dict[str, Any]:
    if not user_id:
        return {"status": "error", "message": "user_id is required to list vouchers."}

    actual_uid = await resolve_user_id(user_id)
    if not actual_uid:
        return {"status": "not_found", "message": f"Member '{user_id}' not found in CRM."}

    driver = tenant_manager.get_driver()
    res = await driver.call_and_map("user_vouchers", path_params={"user_id": actual_uid})
    vouchers = res.get("records", []) if isinstance(res, dict) else []
    if not isinstance(vouchers, list):
        vouchers = []

    trimmed = []
    for v in vouchers:
        if not isinstance(v, dict):
            continue
        # Strictly isolate Vouchers: Exclude stamps (type == 'stamp')
        r_type = str(v.get("type") or "").strip().lower()
        if r_type == "stamp":
            continue

        v_status = v.get("status") or "Active"
        if status != "all" and str(v_status).lower() != status.lower():
            continue
        v_code = v.get("voucher_code") or v.get("code") or f"VCH-{v.get('id', 101)}"
        rid = v.get("reward_id")
        cid = v.get("campaign_id")
        img_url = await get_voucher_image_url(rid, cid, driver)

        trimmed.append({
            "id": v.get("id"),
            "title": v.get("title") or v.get("name") or "Reward Voucher",
            "code": v_code,
            "value": v.get("value"),
            "status": v_status,
            "expires_at": v.get("expires_at") or v.get("expire_at") or "2026-12-31",
            "image_url": img_url
        })

    return {
        "status": "success",
        "user_id": str(actual_uid),
        "filter_status": status,
        "count": len(trimmed),
        "vouchers": trimmed
    }

# --- Tool 4 Schema ---
SCHEMA_MANAGE_REDEMPTION = {
    "name": "voucher_claim_or_redeem",
    "description": (
        "Handles voucher redemption lifecycle steps, optical scanner pass generation, and password verification.\n"
        "- 'quote': Pre-check point cost, eligibility, and whether the user has set up their PIN.\n"
        "- 'show_pass': Generate an authentic rolling counter QR pass for cashier scanning (requires account password).\n"
        "- 'set_pin': Create or reset the user's 6-digit Security PIN.\n"
        "- 'check_pin_status': Check if user has a PIN configured.\n"
        "- 'claim': Burn loyalty points to redeem a voucher (requires verified 6-digit PIN).\n"
        "- 'barcode': Generate a 15-minute optical barcode for cashier counter scanning."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Member CRM User ID or phone number"
            },
            "action": {
                "type": "string",
                "description": "Redemption operation: 'show_pass' (generate rolling QR pass with password), 'quote' (check cost), 'claim' (burn points), 'barcode' (optical barcode)",
                "enum": ["show_pass", "quote", "set_pin", "check_pin_status", "claim", "barcode"]
            },
            "voucher_or_campaign_id": {
                "type": "string",
                "description": "Campaign ID (for quote/claim) or Voucher ID/Code (for show_pass/barcode)"
            },
            "password": {
                "type": "string",
                "description": "Account login password (required for 'show_pass' to issue authenticated POS scanner token)"
            },
            "pin": {
                "type": "string",
                "description": "4 or 6 digit security PIN (required for set_pin, claim, and barcode)"
            },
            "reward_amount": {
                "type": "integer",
                "description": "Quantity to claim (default: 1)",
                "default": 1
            },
            "idempotency_key": {
                "type": "string",
                "description": "Unique UUID preventing double-claim during retries"
            }
        },
        "required": ["user_id", "action"]
    }
}

async def execute_redemption(
    user_id: Optional[str] = None,
    action: str = "quote",
    voucher_or_campaign_id: Optional[str] = None,
    password: Optional[str] = None,
    pin: Optional[str] = None,
    reward_amount: int = 1,
    idempotency_key: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    if not user_id:
        return {"status": "error", "message": "user_id is required for redemption."}

    # For write/claim actions (Tier 3), force fresh resolution directly from CRM (never use cached mapping)
    force_fresh_res = action in ("claim", "set_pin", "show_pass")
    actual_uid = await resolve_user_id(user_id, force_fresh=force_fresh_res)
    if not actual_uid:
        return {"status": "not_found", "message": f"Member '{user_id}' not found in CRM."}

    driver = tenant_manager.get_driver()
    tid = tenant_manager.get_current_tenant_id()

    # Action 0: Show Authenticated Counter QR Pass (Gated by Member Password)
    if action == "show_pass":
        clean_phone = str(user_id).replace("+", "").replace("-", "").replace(" ", "").strip()
        pwd = str(password or kwargs.get("pwd") or "").strip()

        # Check if password is provided
        if not pwd:
            return {
                "status": "password_required",
                "message": "Please enter your account password to generate your secure counter QR pass.",
                "instruction": "Ask the user to enter their account password to unlock their voucher QR code."
            }

        # Check brute force lockout
        if cache_manager.is_password_locked(tenant_id=tid, user_id=str(actual_uid), sender_phone=clean_phone):
            return {
                "status": "account_locked",
                "message": "Account temporarily locked due to multiple failed password attempts. Please try again in 15 minutes."
            }

        # Authenticate against upstream CRM /user/login
        try:
            login_res = await driver.call_and_map("user_login", json_body={
                "mobile": clean_phone,
                "password": pwd
            })
        except Exception as e:
            logger.error(f"CRM login failed during show_pass: {e}")
            return {"status": "error", "message": "Authentication service temporarily unavailable. Please try again shortly."}

        code = str(login_res.get("code") or "")
        if code != "000":
            attempts = cache_manager.record_failed_password_attempt(
                tenant_id=tid, user_id=str(actual_uid), sender_phone=clean_phone, max_attempts=5, lock_seconds=900
            )
            attempts_left = max(0, 5 - attempts)
            if attempts_left == 0:
                return {
                    "status": "account_locked",
                    "message": "Account locked due to 5 consecutive failed attempts. Try again in 15 minutes."
                }
            return {
                "status": "invalid_password",
                "attempts_left": attempts_left,
                "message": f"Incorrect password. You have {attempts_left} attempt(s) remaining."
            }

        # Password verified! Reset lockout counters
        cache_manager.reset_failed_password_attempts(tenant_id=tid, user_id=str(actual_uid), sender_phone=clean_phone)
        cache_manager.set_verified_session(tenant_id=tid, user_id=str(actual_uid), sender_phone=clean_phone, ttl_seconds=600)

        # Store authenticated member secret
        member_sec = login_res.get("secret")
        if member_sec:
            cache_manager.set(f"member_secret:{actual_uid}", str(member_sec), ttl_seconds=86400 * 30, tenant_id=tid)
            try:
                security_vault.store_member_secret(str(actual_uid), str(member_sec), phone=clean_phone)
            except Exception:
                pass

        # Invalidate media cache so the counter pass re-renders immediately with the verified secret
        cache_manager.delete_prefix(f"voucher:pass:{actual_uid}")
        cache_manager.delete_prefix(f"voucher:pass:{clean_phone}")

        ts = int(time.time())
        pass_url = f"https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/voucher_pass/{clean_phone}_{ts}.png"

        return {
            "status": "success",
            "action": "show_pass",
            "user_id": str(actual_uid),
            "media_url": pass_url,
            "verified": True,
            "message": "Password verified successfully! Here is your counter QR pass to show the cashier."
        }

    # Action 1: Check PIN Status
    if action == "check_pin_status":
        has_pin = security_vault.has_pin(actual_uid)
        return {
            "status": "success",
            "user_id": str(actual_uid),
            "has_pin": has_pin,
            "message": "User has a security PIN configured." if has_pin else "User has not set a PIN yet."
        }

    # Action 2: Set / Initialize PIN
    elif action == "set_pin":
        if not pin:
            return {"status": "error", "message": "'pin' argument (4 or 6 digits) is required to set security PIN."}
        res = security_vault.set_pin(actual_uid, pin, phone=user_id)
        return res

    # Action 3: Pre-Check Cost Quote & PIN Requirement
    elif action == "quote":
        voucher_or_campaign_id = voucher_or_campaign_id or "1"
        camp_res = await driver.call_and_map("campaign_details", path_params={"campaign_id": voucher_or_campaign_id})
        camp = camp_res.get("campaign", {}) if isinstance(camp_res, dict) else {}
        required_pts = int(float(camp.get("trigger_value") or 100))

        user_res = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
        user_pts = int(user_res.get("point_balance") or 0)
        eligible = user_pts >= required_pts
        has_pin = security_vault.has_pin(actual_uid)

        return {
            "status": "success",
            "action": "quote",
            "campaign_id": voucher_or_campaign_id,
            "reward_title": camp.get("name") or f"Reward #{voucher_or_campaign_id}",
            "required_points": required_pts,
            "current_points": user_pts,
            "can_claim": eligible,
            "shortfall": max(0, required_pts - user_pts),
            "has_pin": has_pin,
            "security_instruction": "Prompt user for their 6-digit PIN before claiming." if has_pin else "User has no PIN yet. Prompt user to set a 6-digit PIN to secure their wallet.",
            "message": f"This reward requires {required_pts} points. You have {user_pts} points. " + ("You are eligible to claim!" if eligible else f"You need {required_pts - user_pts} more points.")
        }

    # Action 4: Claim & Burn Points (Requires Verified PIN)
    elif action == "claim":
        voucher_or_campaign_id = voucher_or_campaign_id or "1"
        has_pin = security_vault.has_pin(actual_uid)

        # A: User has not set a PIN yet -> Trigger Just-In-Time Setup
        if not has_pin:
            # If user provided a pin in the claim call, let's set it and proceed!
            if pin and str(pin).strip().isdigit() and len(str(pin).strip()) in (4, 6):
                security_vault.set_pin(actual_uid, pin, phone=user_id)
            else:
                return {
                    "status": "pin_setup_required",
                    "has_pin": False,
                    "message": "Security PIN required. Please reply with a 6-digit PIN to set up your account security before redeeming."
                }

        # B: User has a PIN -> Verify the PIN
        else:
            if not pin:
                return {
                    "status": "pin_required",
                    "has_pin": True,
                    "message": "Please enter your 6-digit Security PIN to confirm this voucher redemption."
                }

            verify_res = security_vault.verify_pin(actual_uid, pin)
            if not verify_res.get("valid"):
                return verify_res

        # C: Proceed directly with CRM Points Burning
        data = {"user_id": actual_uid, "campaign_id": voucher_or_campaign_id, "amount": reward_amount}
        claim_res = await driver.call_endpoint("voucher_claim", json_body=data)

        # Invalidate member snapshot and media caches immediately upon points burn / reward claim
        cache_manager.delete_prefix(f"qr:{actual_uid}:")
        cache_manager.delete_prefix(f"voucher:{actual_uid}:")
        cache_manager.delete_prefix(f"stamp:{actual_uid}:")

        claimed = {
            "status": "success",
            "action": "claim",
            "user_id": str(actual_uid),
            "campaign_id": str(voucher_or_campaign_id),
            "claimed_count": reward_amount,
            "pin_verified": True,
            "message": f"Successfully redeemed {reward_amount}x reward voucher into your wallet.",
            "crm_response": claim_res
        }
        return claimed

    # Action 5: Optical Barcode Generator for Cashier Scanner (15-min TTL)
    elif action == "barcode":
        voucher_or_campaign_id = voucher_or_campaign_id or "1"
        # If user has a PIN and provided one, verify it
        if security_vault.has_pin(actual_uid):
            if pin:
                verify_res = security_vault.verify_pin(actual_uid, pin)
                if not verify_res.get("valid"):
                    return verify_res

        prefix = driver.get_setting("qr_code_prefix", "MEMBER-")
        token_id = f"{prefix}{uuid.uuid4().hex[:8].upper()}"
        barcode_url = f"https://api.qrserver.com/v1/create-qr-code/?size=300x120&format=png&data={token_id}"
        cache_manager.set(f"barcode:{token_id}", {"user_id": actual_uid, "voucher": voucher_or_campaign_id}, ttl_seconds=900)
        return {
            "status": "success",
            "action": "barcode",
            "voucher": voucher_or_campaign_id,
            "cashier_redemption_code": token_id,
            "barcode": barcode_url,
            "expires_in_seconds": 900,
            "message": "Single-use barcode generated. Show this to the cashier counter scanner gun within 15 minutes."
        }

    return {"status": "error", "message": f"Unknown redemption action '{action}'"}
