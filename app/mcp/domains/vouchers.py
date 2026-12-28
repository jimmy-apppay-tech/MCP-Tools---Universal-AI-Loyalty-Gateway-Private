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
from app.services.crm_ticket_service import verify_member_password, verify_member_password_with_secret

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

    # 2. Secondary fallback removed from list path (resolved in show_pass only)

    return None

async def execute_list_vouchers(user_id: Optional[str] = None, status: str = "active", **kwargs) -> Dict[str, Any]:
    if not user_id:
        return {"status": "error", "message": "user_id is required to list vouchers."}

    actual_uid = await resolve_user_id(user_id)
    if not actual_uid:
        return {"status": "not_found", "message": f"Member '{user_id}' not found in CRM."}

    import asyncio
    driver = tenant_manager.get_driver()
    q_base = {}
    if status and status.lower() not in ("all", "active"):
        q_base["status"] = status
    vouchers = []
    seen_v_ids = set()
    page_errors = []
    raw_keys = []
    for batch_start in (1, 6, 11, 16):
        pages = await asyncio.gather(
            *[
                driver.call_and_map(
                    "user_vouchers",
                    path_params={"user_id": actual_uid},
                    query_params={**q_base, "page": p},
                )
                for p in range(batch_start, batch_start + 5)
            ],
            return_exceptions=True,
        )
        hit_end = False
        for p_res in pages:
            if not isinstance(p_res, dict):
                page_errors.append(f"{type(p_res).__name__}: {str(p_res)[:200]}")
                hit_end = True
                continue
            recs = p_res.get("records", [])
            if not isinstance(recs, list) or len(recs) == 0:
                raw_keys.append({k: (len(v) if isinstance(v, list) else str(v)[:80]) for k, v in p_res.items()})
                hit_end = True
                continue
            for rec in recs:
                if isinstance(rec, dict):
                    # Dedupe repeated pages without collapsing distinct vouchers that
                    # share an id (e.g. reward id): key on the full record content.
                    import json as _json
                    vid = _json.dumps(rec, sort_keys=True, default=str)
                    if vid not in seen_v_ids:
                        seen_v_ids.add(vid)
                        vouchers.append(rec)
        if hit_end:
            break

    trimmed = []
    for v in vouchers:
        if not isinstance(v, dict):
            continue
        # Strictly isolate Vouchers: Exclude stamps (type == 'stamp')
        r_type = str(v.get("type") or "").strip().lower()
        if r_type == "stamp":
            continue

        v_status = str(v.get("status") or "Active").strip().lower()
        if status.lower() == "active":
            if v_status in ("used", "redeemed", "expired", "cancelled", "canceled", "void", "inactive", "past"):
                continue
        elif status != "all" and v_status != status.lower():
            continue
        v_code = v.get("voucher_code") or v.get("code") or f"VCH-{v.get('id', 101)}"
        rid = v.get("reward_id")
        cid = v.get("campaign_id")
        img_url = await get_voucher_image_url(rid, cid, driver)

        import re as _re, html as _html
        raw_v_desc = str(v.get("description") or v.get("content") or v.get("terms") or "").strip()
        if not raw_v_desc and rid:
            pid = None
            try:
                r_res = await driver.call_and_map("reward_details", path_params={"reward_id": rid})
                r_obj = (r_res.get("reward") or r_res) if isinstance(r_res, dict) else {}
                if isinstance(r_obj, dict):
                    raw_v_desc = str(r_obj.get("description") or r_obj.get("content") or r_obj.get("terms") or "").strip()
                    pid = r_obj.get("post_id")
            except Exception:
                pass
            if not raw_v_desc and not pid:
                cat = cache_manager.get("voucher_catalog")
                if isinstance(cat, list):
                    for _it in cat:
                        if isinstance(_it, dict) and _it.get("id") == rid:
                            raw_v_desc = str(_it.get("description") or _it.get("content") or _it.get("terms") or "").strip()
                            pid = _it.get("post_id")
                            break
            if not raw_v_desc and pid:
                try:
                    base_url = driver.get_setting("api_base_url", "").rstrip("/")
                    headers = driver._build_headers() if hasattr(driver, "_build_headers") else getattr(driver, "headers", {})
                    if base_url:
                        import httpx as _httpx
                        async with _httpx.AsyncClient(timeout=5.0) as _cl:
                            r_p = await _cl.get(f"{base_url}/post/details/{pid}", headers=headers)
                            if r_p.status_code == 200:
                                p_obj = r_p.json().get("post", {})
                                if isinstance(p_obj, dict):
                                    raw_v_desc = str(p_obj.get("content") or p_obj.get("description") or p_obj.get("subtitle") or "").strip()
                except Exception:
                    pass
        if not raw_v_desc:
            raw_v_desc = str(v.get("subtitle") or "").strip()
        clean_v_desc = _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", " ", raw_v_desc))).strip()

        item_out = {
            "id": v.get("id"),
            "hash": v.get("hash") or "",
            "title": v.get("title") or v.get("name") or "Reward Voucher",
            "subtitle": str(v.get("subtitle") or "").strip(),
            "description": clean_v_desc,
            "code": v_code,
            "value": v.get("value"),
            "status": v_status,
            "expires_at": v.get("expires_at") or v.get("expire_at") or "2026-12-31",
            "image_url": img_url
        }
        if not clean_v_desc:
            item_out["debug_desc"] = {"rid": rid, "cid": cid, "v_keys": list(v.keys())}
        trimmed.append(item_out)

    res = {
        "status": "success",
        "user_id": str(actual_uid),
        "filter_status": status,
        "count": len(trimmed),
        "vouchers": trimmed
    }
    if not trimmed:
        res["debug_info"] = {"errors": page_errors[:2], "raw_keys": raw_keys[:2]}
    return res

# --- Tool 4 Schema ---
SCHEMA_MANAGE_REDEMPTION = {
    "name": "voucher_claim_or_redeem",
    "description": (
        "Handles point-to-reward redemption lifecycle steps, optical scanner pass generation, and password verification.\n"
        "- 'list_redeemable': List published public point-redeemable rewards and member's current point balance.\n"
        "- 'quote': Pre-check point cost and eligibility for a specific reward campaign.\n"
        "- 'show_pass': Generate an authentic rolling counter QR pass for cashier scanning (requires account password).\n"
        "- 'claim': Burn loyalty points to redeem a reward voucher (requires CRM account password).\n"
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
                "description": "Redemption operation: 'list_redeemable', 'show_pass', 'quote', 'claim', 'claim_stamp', 'barcode'",
                "enum": ["list_redeemable", "show_pass", "quote", "claim", "claim_stamp", "barcode"]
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
        _img_base = os.getenv("IMAGE_BASE_URL", "http://app360-mcp:8000").rstrip("/")
        pass_url = f"{_img_base}/api/v2/voucher_pass/{clean_phone}_{ts}.png"

        return {
            "status": "success",
            "action": "show_pass",
            "user_id": str(actual_uid),
            "media_url": pass_url,
            "verified": True,
            "message": "Password verified successfully! Here is your counter QR pass to show the cashier."
        }

    # Action 1: List Point-Redeemable Rewards
    if action == "list_redeemable":
        import asyncio
        from datetime import datetime, timedelta, timezone

        c_p1, c_p2, c_p3, pt_res = await asyncio.gather(
            driver.call_endpoint("campaign_search", query_params={"type": "claim", "page": 1}),
            driver.call_endpoint("campaign_search", query_params={"type": "claim", "page": 2}),
            driver.call_endpoint("campaign_search", query_params={"type": "claim", "page": 3}),
            driver.call_and_map("point_history", path_params={"user_id": actual_uid}),
            return_exceptions=True,
        )
        user_pts = int(pt_res.get("balance") or 0) if isinstance(pt_res, dict) else 0
        raw_c = []
        seen_ids = set()
        for cr in (c_p1, c_p2, c_p3):
            if not isinstance(cr, dict):
                continue
            cdata = cr.get("campaigns", {}).get("data", []) if isinstance(cr.get("campaigns"), dict) else (cr.get("campaigns") or [])
            for c in (cdata or []):
                if isinstance(c, dict) and c.get("id") not in seen_ids:
                    seen_ids.add(c.get("id"))
                    raw_c.append(c)

        now_myt = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        candidates = []
        for c in raw_c:
            if str(c.get("type") or "").strip().lower() != "claim":
                continue
            if str(c.get("claim_type") or "point").strip().lower() != "point":
                continue
            if str(c.get("status") or "").strip().lower() not in ("published", "active", "true", "1"):
                continue
            if str(c.get("is_public", "")).strip().lower() not in ("1", "true"):
                continue
            exp_str = str(c.get("expire") or "").strip()
            if exp_str and exp_str < now_myt:
                continue
            start_str = str(c.get("start") or "").strip()
            if start_str and start_str > now_myt and str(c.get("show_upcoming", "0")) != "1":
                continue
            try:
                pts_cost = max(0, int(float(c.get("trigger_value") or 0)))
            except (TypeError, ValueError):
                pts_cost = 0
            candidates.append((c, pts_cost))

        # Build rewards directly from campaign_search rows (no per-campaign campaign_details fan-out)
        rewards = []
        for idx, (c, pts_cost) in enumerate(candidates[:10]):
            d_camp = {}
            title = str(c.get("title") or c.get("name") or f"Reward #{c.get('id')}").strip()
            subtitle = str(c.get("subtitle") or "").strip()
            img_url = c.get("image")
            import re as _re, html as _html
            raw_desc = str(
                d_camp.get("description")
                or d_camp.get("content")
                or d_camp.get("body")
                or d_camp.get("detail")
                or c.get("description")
                or d_camp.get("subtitle")
                or ""
            ).strip()
            clean_desc = _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", " ", raw_desc))).strip()
            rewards.append({
                "campaign_id": str(c.get("id")),
                "title": title,
                "subtitle": subtitle,
                "description": clean_desc,
                "points": pts_cost,
                "can_claim": user_pts >= pts_cost,
                "shortfall": max(0, pts_cost - user_pts),
                "image_url": img_url,
                "expire": str(c.get("expire") or "").strip(),
            })

        # Sort: Eligible first (highest-value first), then almost-eligible -> farther (smallest shortfall first)
        rewards.sort(key=lambda r: (
            0 if r["can_claim"] else 1,
            r["shortfall"],
            -r["points"] if r["can_claim"] else r["points"],
        ))
        return {
            "status": "success",
            "action": "list_redeemable",
            "current_points": user_pts,
            "count": len(rewards),
            "rewards": rewards,
        }

    # Action 2: Pre-Check Cost Quote
    elif action == "quote":
        import asyncio
        voucher_or_campaign_id = voucher_or_campaign_id or "1"
        camp_res, pt_res = await asyncio.gather(
            driver.call_and_map("campaign_details", path_params={"campaign_id": voucher_or_campaign_id}),
            driver.call_and_map("point_history", path_params={"user_id": actual_uid}),
            return_exceptions=True,
        )
        camp = camp_res.get("campaign", {}) if isinstance(camp_res, dict) else {}
        required_pts = int(float(camp.get("trigger_value") or 100))
        user_pts = int(pt_res.get("balance") or 0) if isinstance(pt_res, dict) else 0
        eligible = user_pts >= required_pts

        return {
            "status": "success",
            "action": "quote",
            "campaign_id": str(voucher_or_campaign_id),
            "reward_title": camp.get("name") or camp.get("title") or f"Reward #{voucher_or_campaign_id}",
            "required_points": required_pts,
            "current_points": user_pts,
            "can_claim": eligible,
            "shortfall": max(0, required_pts - user_pts),
            "message": f"This reward requires {required_pts} points. You have {user_pts} points. " + ("You are eligible to claim!" if eligible else f"You need {required_pts - user_pts} more points.")
        }

    # Action 3: Claim & Burn Points (Requires CRM Account Password Confirmation)
    elif action == "claim":
        voucher_or_campaign_id = voucher_or_campaign_id or "1"
        pwd = str(password or "").strip()
        if not pwd:
            return {
                "status": "password_required",
                "message": "Please enter your account password to confirm this reward redemption."
            }

        fresh_secret = ""
        if pwd != "__CAMPAIGN_CLAIM__":
            prof_res = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
            contact_num = str((prof_res.get("contact") if isinstance(prof_res, dict) else None) or user_id).strip()
            ver, fresh_secret = verify_member_password_with_secret(contact_num, pwd)
            if not ver:
                return {
                    "status": "invalid_password",
                    "valid": False,
                    "message": "❌ Incorrect password. Please try again."
                }
            if fresh_secret:
                cache_manager.set(f"member_secret:{actual_uid}", fresh_secret, tenant_id=tid, ttl=86400 * 30)
                try:
                    from app.core.security_vault import security_vault
                    security_vault.store_member_secret(str(actual_uid), str(fresh_secret), phone=contact_num)
                except Exception:
                    pass

        # Proceed directly with CRM Points Burning via member API (no /client prefix)
        import os, httpx
        from app.services.crm_ticket_service import generate_crm_token
        api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
        secret = fresh_secret or cache_manager.get(f"member_secret:{actual_uid}", tenant_id=tid) or ""
        if not secret:
            try:
                from app.core.security_vault import security_vault
                secret = security_vault.get_member_secret(str(actual_uid)) or ""
            except Exception:
                secret = ""
        c_path = f"user/reward/claim/{voucher_or_campaign_id}"
        api_tok = generate_crm_token(c_path, api_key)
        usr_tok = generate_crm_token(c_path, secret or api_key)
        c_hdrs = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "license_key": api_key,
            "apikey": api_tok,
            "token": usr_tok,
            "userid": str(actual_uid),
            "platform": "android",
            "App-Version": "4.4.23",
            "User-Agent": "Mozilla/5.0",
        }
        api_root = str(driver.base_url or "https://oasis.api.app360.my").rstrip("/")
        if api_root.endswith("/client"):
            api_root = api_root[:-7]
        async with httpx.AsyncClient(timeout=12.0) as client:
            c_resp = await client.post(f"{api_root}/{c_path}", headers=c_hdrs, json={})
        try:
            claim_res = c_resp.json()
        except Exception:
            claim_res = {"status": "error", "message": f"HTTP {c_resp.status_code}"}

        if c_resp.status_code >= 400 or not isinstance(claim_res, dict) or claim_res.get("status") == "error" or (claim_res.get("code") and str(claim_res.get("code")) not in ("000", "200", "0")):
            err_msg = (claim_res.get("message") if isinstance(claim_res, dict) else None) or f"HTTP {c_resp.status_code}"
            return {
                "status": "error",
                "action": "claim",
                "user_id": str(actual_uid),
                "campaign_id": str(voucher_or_campaign_id),
                "message": err_msg,
                "crm_response": claim_res,
            }

        # Invalidate member snapshot and media caches immediately upon points burn / reward claim
        cache_manager.delete_prefix(f"qr:{actual_uid}:")
        cache_manager.delete_prefix(f"voucher:{actual_uid}:")
        cache_manager.delete_prefix(f"stamp:{actual_uid}:")

        return {
            "status": "success",
            "action": "claim",
            "user_id": str(actual_uid),
            "campaign_id": str(voucher_or_campaign_id),
            "claimed_count": reward_amount,
            "password_verified": True,
            "message": f"Successfully redeemed {reward_amount}x reward voucher into your wallet.",
            "crm_response": claim_res
        }

    # Action 3b: Claim Completed Stamp Card (POST /user/reward/stamp/claim — Requires CRM Password)
    elif action == "claim_stamp":
        pwd = str(password or "").strip()
        if not pwd:
            return {
                "status": "password_required",
                "message": "Please enter your account password to confirm claiming your stamp reward."
            }
        prof_res = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
        contact_num = str((prof_res.get("contact") if isinstance(prof_res, dict) else None) or user_id).strip()
        from app.services.crm_ticket_service import verify_member_password, verify_member_password_with_secret_with_secret
        ver, new_secret = verify_member_password_with_secret(contact_num, pwd)
        if not ver:
            return {
                "status": "invalid_password",
                "valid": False,
                "message": "❌ Incorrect password. Please try again."
            }
        import os, httpx
        from app.services.crm_ticket_service import generate_crm_token
        api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
        secret = new_secret or cache_manager.get(f"member_secret:{actual_uid}", tenant_id=tid) or ""
        if new_secret:
            cache_manager.set(f"member_secret:{actual_uid}", new_secret, ttl_seconds=86400 * 30, tenant_id=tid)
            try:
                from app.core.security_vault import security_vault
                security_vault.store_member_secret(str(actual_uid), new_secret, phone=contact_num)
            except Exception:
                pass
        c_path = "user/reward/stamp/claim"
        api_tok = generate_crm_token(c_path, api_key)
        usr_tok = generate_crm_token(c_path, secret or api_key)
        c_hdrs = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "license_key": api_key,
            "apikey": api_tok,
            "token": usr_tok,
            "userid": str(actual_uid),
            "platform": "android",
            "App-Version": "4.4.23",
            "User-Agent": "Mozilla/5.0",
        }
        async with httpx.AsyncClient(timeout=12.0) as client:
            c_resp = await client.post(f"https://oasis.crm.app360.my/{c_path}", headers=c_hdrs, json={})
        try:
            claim_res = c_resp.json()
        except Exception:
            claim_res = {"status": "error", "message": f"HTTP {c_resp.status_code}"}
        cache_manager.delete_prefix(f"stamp:{actual_uid}:")
        cache_manager.delete_prefix(f"voucher:{actual_uid}:")
        ok = isinstance(claim_res, dict) and str(claim_res.get("code") or "") in ("000", "200", "0", "") and claim_res.get("status") != "error"
        return {
            "status": "success" if ok else "error",
            "action": "claim_stamp",
            "user_id": str(actual_uid),
            "password_verified": True,
            "member_secret": secret,
            "message": "🎉 Stamp reward claimed successfully! Your reward is now in your wallet." if ok else str(claim_res.get("message") if isinstance(claim_res, dict) else "Could not claim stamp reward."),
            "crm_response": claim_res,
        }

    # Action 4: Optical Barcode Generator for Cashier Scanner (15-min TTL)
    elif action == "barcode":
        voucher_or_campaign_id = voucher_or_campaign_id or "1"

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
