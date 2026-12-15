import os

MALAYSIA_STATES = {

    "johor": "MY-01", "kedah": "MY-02", "kelantan": "MY-03", "melaka": "MY-04",

    "malacca": "MY-04", "negeri sembilan": "MY-05", "pahang": "MY-06", "penang": "MY-07",

    "pulau pinang": "MY-07", "perak": "MY-08", "perlis": "MY-09", "selangor": "MY-10",

    "terengganu": "MY-11", "sabah": "MY-12", "sarawak": "MY-13",

    "kuala lumpur": "MY-14", "wilayah persekutuan kuala lumpur": "MY-14", "kl": "MY-14",

    "labuan": "MY-15", "wilayah persekutuan labuan": "MY-15",

    "putrajaya": "MY-16", "wilayah persekutuan putrajaya": "MY-16"

}



STATE_CODE_TO_NAME = {

    "MY-01": "Johor", "MY-02": "Kedah", "MY-03": "Kelantan", "MY-04": "Melaka",

    "MY-05": "Negeri Sembilan", "MY-06": "Pahang", "MY-07": "Penang", "MY-08": "Perak",

    "MY-09": "Perlis", "MY-10": "Selangor", "MY-11": "Terengganu", "MY-12": "Sabah",

    "MY-13": "Sarawak", "MY-14": "Kuala Lumpur", "MY-15": "Labuan", "MY-16": "Putrajaya"

}



"""

Tool 8: Account Lifecycle & Dynamic Registration Domain

100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.

Dynamic CRM Form inspection, customer registration, member availability check, profile updates, and digital wallet top-up requests.

"""



import asyncio
import json
import re
import logging
from typing import Dict, Any, Optional
import httpx

from app.services.tenant_manager import tenant_manager
from app.services.universal_crm_driver import looks_like_html, strip_html_to_text
from app.mcp.utils.resolver import resolve_user_id
from app.core.security_vault import security_vault
from app.core.cache import cache_manager

logger = logging.getLogger("account_lifecycle")


def _safe_raw_error(raw_val: Any, max_len: int = 300) -> str:
    """Convert raw error payloads into bounded plain text without HTML markup."""
    if raw_val is None:
        return ""
    if isinstance(raw_val, (dict, list)):
        try:
            text = json.dumps(raw_val, ensure_ascii=False)
        except Exception:
            text = str(raw_val)
    else:
        text = str(raw_val)
    text = text.strip()
    if not text:
        return ""
    if looks_like_html(text):
        return strip_html_to_text(text, max_len=max_len)
    collapsed = " ".join(text.split())
    if len(collapsed) > max_len:
        return collapsed[: max_len - 3].rstrip() + "..."
    return collapsed


def _build_register_error(code: str, message: str, raw: Any = "") -> Dict[str, Any]:
    """Return the standardized registration error envelope."""
    safe_message = strip_html_to_text(message) if looks_like_html(message) else str(message).strip()
    safe_raw = _safe_raw_error(raw)
    return {
        "status": "error",
        "message": safe_message,
        "error": {
            "code": code,
            "message": safe_message,
            "raw": safe_raw,
        },
    }


def _normalize_register_crm_error(res: Any) -> Dict[str, Any]:
    """Classify any CRM failure or non-JSON response during registration into a clean envelope."""
    if not isinstance(res, dict):
        raw_str = _safe_raw_error(res)
        if looks_like_html(str(res or "")) or "500" in raw_str or "502" in raw_str or "503" in raw_str:
            return _build_register_error(
                "CRM_SERVER_ERROR",
                "The loyalty system encountered a temporary error. Please try again shortly.",
                raw_str,
            )
        return _build_register_error(
            "REGISTRATION_FAILED",
            "Registration could not be completed. Please try again.",
            raw_str,
        )

    http_status = res.get("http_status")
    if http_status is None and isinstance(res.get("code"), int) and res.get("code") >= 400:
        http_status = res.get("code")

    raw_source = res.get("raw") if res.get("raw") is not None else res
    safe_raw = _safe_raw_error(raw_source)
    msg_candidate = str(res.get("message") or res.get("error") or "").strip()
    if looks_like_html(msg_candidate):
        msg_candidate = strip_html_to_text(msg_candidate)
    errors_field = res.get("errors")
    combined_lower = f"{msg_candidate} {safe_raw} {errors_field or ''}".lower()
    crm_code = str(res.get("code") or "").strip().upper()

    if crm_code == "TIMEOUT" or "timed out" in combined_lower or "timeout" in combined_lower:
        return _build_register_error(
            "CRM_TIMEOUT",
            "The loyalty system is taking too long to respond. Please try again in a moment.",
            safe_raw or msg_candidate,
        )

    if crm_code == "REQUEST_FAILED" and any(k in combined_lower for k in ("connect", "dns", "refused", "unreachable", "network")):
        return _build_register_error(
            "CRM_UNAVAILABLE",
            "The loyalty system is temporarily unavailable. Please try again shortly.",
            safe_raw or msg_candidate,
        )

    if isinstance(http_status, int) and http_status >= 500:
        return _build_register_error(
            "CRM_SERVER_ERROR",
            "The loyalty system encountered a temporary error. Please try again shortly.",
            safe_raw or f"HTTP {http_status}",
        )

    if http_status == 429 or "too many requests" in combined_lower or "rate limit" in combined_lower:
        return _build_register_error(
            "RATE_LIMITED",
            "Too many registration attempts. Please wait a moment and try again.",
            safe_raw or msg_candidate,
        )

    has_dup_word = any(w in combined_lower for w in ("exist", "already", "taken", "duplicate", "registered", "in use"))
    if has_dup_word and any(w in combined_lower for w in ("phone", "contact", "mobile", "number", "msisdn")):
        return _build_register_error(
            "PHONE_EXISTS",
            "This phone number is already registered.",
            safe_raw or msg_candidate,
        )

    if has_dup_word and "email" in combined_lower:
        return _build_register_error(
            "EMAIL_EXISTS",
            "This email address is already registered.",
            safe_raw or msg_candidate,
        )

    if "already registered" in combined_lower:
        return _build_register_error(
            "PHONE_EXISTS",
            "This phone number is already registered.",
            safe_raw or msg_candidate,
        )

    if any(w in combined_lower for w in ("referral", "referrer")) and any(w in combined_lower for w in ("invalid", "not found", "exist")):
        return _build_register_error(
            "INVALID_REFERRAL",
            "The referral code provided is invalid or not found.",
            safe_raw or msg_candidate,
        )

    if any(w in combined_lower for w in ("birthday", "birth_date", "dob")) and any(w in combined_lower for w in ("invalid", "format", "valid")):
        return _build_register_error(
            "INVALID_BIRTHDAY",
            "Please provide a valid birthday date (YYYY-MM-DD).",
            safe_raw or msg_candidate,
        )

    if any(w in combined_lower for w in ("phone", "contact", "mobile")) and any(w in combined_lower for w in ("invalid", "format", "valid")):
        return _build_register_error(
            "INVALID_PHONE",
            "Please provide a valid phone number.",
            safe_raw or msg_candidate,
        )

    if any(w in combined_lower for w in ("required", "missing", "cannot be blank", "is mandatory")):
        clean_msg = msg_candidate if msg_candidate and not msg_candidate.lower().startswith("crm returned") else "Please provide all required registration fields."
        return _build_register_error(
            "MISSING_REQUIRED_FIELD",
            clean_msg,
            safe_raw or msg_candidate,
        )

    if http_status in (401, 403):
        return _build_register_error(
            "CRM_AUTH_ERROR",
            "Unable to complete registration due to a gateway configuration error.",
            safe_raw or f"HTTP {http_status}",
        )

    if http_status in (400, 422) or errors_field or (crm_code and crm_code != "000"):
        clean_msg = msg_candidate if msg_candidate and not msg_candidate.lower().startswith("crm upstream") else "Please check your registration details and try again."
        return _build_register_error(
            "VALIDATION_ERROR",
            clean_msg,
            safe_raw or msg_candidate,
        )

    clean_fallback = msg_candidate if msg_candidate else "Registration could not be completed. Please try again."
    return _build_register_error(
        "REGISTRATION_FAILED",
        clean_fallback,
        safe_raw or msg_candidate,
    )


def _extract_brand_urls(driver) -> Dict[str, str]:
    """Return configured portal URLs without leaking Oasis URLs to non-Oasis tenants."""
    tid = (getattr(driver, "tenant_id", None) or "").lower()
    is_oasis = tid in ("", "oasis", "app360")
    return {
        "outlets_page_url": driver.get_setting(
            "outlets_page_url",
            "https://oasis.member.app360.my/tabs/outlet?label=Outlets" if is_oasis else "",
        ),
        "campaigns_page_url": driver.get_setting(
            "campaigns_page_url",
            "https://oasis.member.app360.my/tabs/campaign?label=Campaigns" if is_oasis else "",
        ),
        "promotions_page_url": driver.get_setting(
            "promotions_page_url",
            "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12" if is_oasis else "",
        ),
    }


async def _fetch_tenant_marketing_and_profile_schema(driver, profile_form_id: int = 2, include_set: Optional[set] = None) -> Dict[str, Any]:
    """
    Fetch tenant-level marketing campaigns, promotions, and dynamic profile fields live from CRM.
    Zero-caching so newly published or edited campaigns and promos appear instantly without waiting.
    """
    camps_list = []
    promos_list = []
    ads_list = []
    banners_list = []
    profile_fields = []

    def _want(k: str) -> bool:
        return include_set is None or k in include_set

    try:
        async def _noop():
            return None

        camp_task = driver.call_and_map("campaign_search") if _want("campaigns") else _noop()
        promo_task = driver.call_and_map("promotions") if _want("promotions") else _noop()
        ads_task = driver.call_and_map("advertisements") if _want("advertisements") else _noop()
        banner_task = driver.call_and_map("banners") if _want("banners") else _noop()
        pf_task = driver.call_and_map("dynamic_form", path_params={"form_id": profile_form_id}) if _want("profile_fields") else _noop()

        async def _fetch_live_client_settings():
            try:
                import httpx
                from app.services.crm_ticket_service import generate_crm_token
                s_path = "user/client/settings"
                s_tok = generate_crm_token(s_path, os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", ""))
                s_hdrs = {
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "license_key": os.getenv("CRM_API_KEY", ""),
                    "apikey": s_tok,
                    "token": s_tok,
                    "platform": "android",
                    "App-Version": "4.4.23",
                }
                async with httpx.AsyncClient(timeout=3.0) as client:
                    sr = await client.get(f"https://oasis.crm.app360.my/{s_path}", headers=s_hdrs)
                if sr.status_code == 200:
                    return sr.json()
            except Exception:
                pass
            return {}

        c_res, p_res, ads_res, b_res, pf_res, cfg_res = await asyncio.wait_for(
            asyncio.gather(camp_task, promo_task, ads_task, banner_task, pf_task, _fetch_live_client_settings(), return_exceptions=True),
            timeout=3.5
        )

        if isinstance(b_res, dict) and "banners" in b_res:
            raw_b = b_res["banners"]
            if isinstance(raw_b, list):
                for b in raw_b:
                    if isinstance(b, dict):
                        img = b.get("image")
                        img_url = None
                        if isinstance(img, dict):
                            img_url = img.get("src") or img.get("url")
                        elif isinstance(img, str) and img.startswith("http"):
                            img_url = img
                        elif b.get("image_url"):
                            img_url = b.get("image_url")
                        banners_list.append({
                            "id": b.get("id"),
                            "title": b.get("title") or b.get("name") or "Featured Banner",
                            "subtitle": b.get("subtitle") or "",
                            "image_url": img_url
                        })
                        if len(banners_list) >= 5:
                            break

        if isinstance(ads_res, dict) and "advertisements" in ads_res:
            raw_ads = ads_res["advertisements"]
            if isinstance(raw_ads, list):
                for ad in raw_ads:
                    if isinstance(ad, dict):
                        img = ad.get("image")
                        img_url = None
                        if isinstance(img, dict):
                            img_url = img.get("src") or img.get("url")
                        elif isinstance(img, str) and img.startswith("http"):
                            img_url = img
                        elif ad.get("image_url"):
                            img_url = ad.get("image_url")
                        ads_list.append({
                            "id": ad.get("id"),
                            "title": ad.get("title") or ad.get("name") or "Featured Promotion",
                            "image_url": img_url,
                            "content": ad.get("content") or ad.get("description") or ""
                        })
                        if len(ads_list) >= 5:
                            break

        if isinstance(c_res, dict) and "campaigns" in c_res:
            raw_c = c_res["campaigns"]
            if isinstance(raw_c, list):
                camps_list = [{
                    "id": c.get("id"),
                    "title": c.get("name") or c.get("title"),
                    "type": c.get("type"),
                    "trigger_value": c.get("trigger_value"),
                    "expire": c.get("expire"),
                    "image_url": c.get("image")
                } for c in raw_c if isinstance(c, dict) and str(c.get("status", "")).lower() in ("published", "active", "true", "1") and str(c.get("is_public", "")).lower() in ("1", "true")][:5]

        if isinstance(p_res, dict) and "promotions" in p_res:
            raw_p = p_res["promotions"]
            if isinstance(raw_p, list):
                for p in raw_p:
                    if isinstance(p, dict):
                        img = p.get("image")
                        img_url = None
                        if isinstance(img, dict):
                            img_url = img.get("src") or img.get("url")
                        elif isinstance(img, str) and img.startswith("http"):
                            img_url = img
                        elif p.get("image_url"):
                            img_url = p.get("image_url")
                        promos_list.append({
                            "id": p.get("id"),
                            "title": p.get("title") or p.get("name"),
                            "subtitle": p.get("subtitle") or "",
                            "image_url": img_url
                        })
                        if len(promos_list) >= 8:
                            break

        if isinstance(pf_res, dict):
            cols = pf_res.get("columns", [])
            if not cols and isinstance(pf_res.get("form"), dict):
                cols = pf_res.get("form", {}).get("columns", [])
            for col in (cols or []):
                if isinstance(col, dict):
                    pk = col.get("prefill") or str(col.get("name", "")).lower().replace(" ", "_")
                    pname = col.get("name") or pk
                    is_ed = bool(col.get("editable", 1))
                    profile_fields.append({
                        "key": pk,
                        "name": pname,
                        "is_editable": is_ed,
                        "type": col.get("type", "text")
                    })
    except Exception as e:
        logger.warning(f"Failed to fetch tenant marketing/profile schema for {tid}: {e}")

    live_cfg = cfg_res if isinstance(cfg_res, dict) else {}
    result = {
        "campaigns": camps_list,
        "promotions": promos_list,
        "advertisements": ads_list,
        "banners": banners_list,
        "profile_fields": profile_fields,
        "merchant_name": str(live_cfg.get("merchant_name") or "").strip(),
        "logo_url": (live_cfg.get("image_id") or {}).get("src") if isinstance(live_cfg.get("image_id"), dict) else None,
        "colours": live_cfg.get("colours") if isinstance(live_cfg.get("colours"), dict) else {},
        "modules": live_cfg.get("modules") if isinstance(live_cfg.get("modules"), dict) else {},
    }
    return result


async def _fetch_voucher_catalog_map(driver) -> Dict[int, Dict[str, Any]]:
    """
    Fetch and cache tenant voucher catalog definition map (keyed by reward_id).
    Extracts description, terms, and min_spend directly from CRM /vouchers.
    """
    tid = (getattr(driver, "tenant_id", None) or "default").lower()
    cache_key = "tenant_voucher_catalog_map_v1"
    cached = cache_manager.get(cache_key, tenant_id=tid)
    if isinstance(cached, dict) and cached:
        return cached

    catalog_map = {}
    try:
        base_url = driver.base_url
        headers = driver.headers
        async with httpx.AsyncClient(timeout=4.0) as client:
            r = await client.get(f"{base_url}/vouchers", headers=headers)
            if r.status_code == 200:
                raw_items = r.json().get("result", [])
                if isinstance(raw_items, list):
                    for item in raw_items:
                        rid = item.get("id")
                        if rid:
                            catalog_map[rid] = {
                                "description": item.get("description") or "",
                                "terms": item.get("terms") or "",
                                "min_spend": str(item.get("min_spend") or "").strip()
                            }
    except Exception as e:
        logger.warning(f"Failed to fetch voucher catalog map for {tid}: {e}")

    cache_manager.set(cache_key, catalog_map, ttl_seconds=300, tenant_id=tid)
    return catalog_map


async def _fetch_tenant_guest_registration_schema(driver, form_id: int = 1) -> Dict[str, Any]:
    """
    Fetch dynamic registration form schema for new guest sign-ups 100% LIVE from CRM.
    Zero-caching so form schema changes in App360 reflect immediately.
    """
    form_schema = []
    try:
        form_res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})
        cols = form_res.get("columns", []) if isinstance(form_res, dict) else []
        if isinstance(cols, list):
            for f in cols:
                if isinstance(f, dict):
                    form_schema.append({
                        "field_id": f.get("id"),
                        "field_name": f.get("name") or f.get("title"),
                        "field_key": f.get("prefill") or str(f.get("name", "")).lower().replace(" ", "_"),
                        "type": f.get("type", "text"),
                        "is_required": bool(f.get("required", 0)),
                        "options": f.get("select_options") or None,
                        "is_editable": bool(f.get("editable", 1))
                    })
    except Exception as e:
        logger.warning(f"Failed to fetch guest registration schema live from CRM: {e}")

    return {"registration_fields": form_schema}



SCHEMA = {
    "name": "member_manage_account",

    "description": (

        "Manage member onboarding, check member registration availability by phone/email, "

        "inspect live dynamic CRM form schemas, and register new members into the loyalty system."

    ),

    "inputSchema": {

        "type": "object",

        "properties": {

            "action": {

                "type": "string",

                "enum": ["check_availability", "get_form", "compile_meta_flow", "sync_meta_flow", "register", "update_profile"],

                "description": (

                    "Lifecycle action to execute:\n"

                    "- 'check_availability': Check if a phone number or email is already registered before onboarding.\n"

                    "- 'get_form': Inspect live registration form schema and mandatory fields from CRM.\n"

                    "- 'register': Onboard a new member into the loyalty system.\n"

                    "- 'update_profile': Update contact or demographic details for an existing member.\n"

                    "- 'topup': Generate an automated balance top-up payment gateway request."

                )

            },

            "user_id": {

                "type": "string",

                "description": "Phone number, email, or User ID to check or update."

            },

            "form_id": {

                "type": "integer",

                "default": 1,

                "description": "Form ID for dynamic schema retrieval (default is 1 for primary member registration)."

            },

            "include": {

                "type": "array",

                "items": {"type": "string"},

                "description": "Optional list of blocks to fetch for check_availability (e.g. ['member'], ['outlets'], ['member', 'advertisements']). Omit to fetch all blocks."

            },

            "data": {

                "type": "object",

                "description": "Form payloads matching the dynamic CRM form schema or update/topup payload."

            }

        },

        "required": ["action"]

    }

}



async def execute(

    action: str,

    form_id: int = 1,

    user_id: Optional[str] = None,

    data: Optional[Dict[str, Any]] = None,

    **kwargs

) -> Dict[str, Any]:

    """Execute customer lifecycle actions."""

    data = data or {}

    driver = tenant_manager.get_driver()



    # Action 1: Dynamic Member Availability Check

    if action == "check_availability":

        raw_include = kwargs.get("include") or data.get("include")
        include_set = (
            {str(x).strip().lower() for x in raw_include if str(x).strip()}
            if isinstance(raw_include, (list, tuple, set)) and len(raw_include) > 0
            else None
        )

        def _want(key: str) -> bool:
            return include_set is None or key in include_set

        async def _noop():
            return None

        from app.mcp.domains.outlets import fetch_dynamic_crm_outlets
        profile_form_id = driver.get_setting("profile_form_id", 2)
        need_mktg = include_set is None or any(
            k in include_set for k in ("campaigns", "promotions", "advertisements", "banners", "profile_fields", "brand", "member")
        )

        # Public static-only path (Phase S3): no member lookup when only static blocks are requested
        if include_set is not None and not any(
            k in include_set for k in ("member", "points", "vouchers", "stamps", "transactions", "cards")
        ):
            t_outlets = fetch_dynamic_crm_outlets(driver) if _want("outlets") else _noop()
            t_mktg = _fetch_tenant_marketing_and_profile_schema(driver, profile_form_id=profile_form_id, include_set=include_set) if need_mktg else _noop()
            t_reg = _fetch_tenant_guest_registration_schema(driver, form_id=form_id) if _want("registration_fields") else _noop()
            outlets_data, mktg_data, reg_data = await asyncio.wait_for(
                asyncio.gather(t_outlets, t_mktg, t_reg, return_exceptions=True),
                timeout=5.0,
            )
            outlets_data = outlets_data if isinstance(outlets_data, list) else []
            mktg_data = mktg_data if isinstance(mktg_data, dict) else {}
            reg_data = reg_data if isinstance(reg_data, dict) else {}
            brand_name = mktg_data.get("merchant_name") or driver.get_setting("brand_name", "Loyalty")
            currency = driver.get_setting("currency", "RM")
            allowed_hosts = driver.get_setting("allowed_media_hosts", ["app360.my", "digitaloceanspaces.com", "cloudinary.com"])
            brand_urls = _extract_brand_urls(driver)
            static_res: Dict[str, Any] = {
                "status": "static",
                "brand_name": brand_name,
                "brand_config": {"brand_name": brand_name, "currency": currency, "allowed_media_hosts": allowed_hosts},
                "outlets_page_url": brand_urls["outlets_page_url"],
                "campaigns_page_url": brand_urls["campaigns_page_url"],
                "promotions_page_url": brand_urls["promotions_page_url"],
            }
            if _want("outlets"):
                static_res["outlets"] = outlets_data
            if _want("campaigns"):
                static_res["campaigns"] = mktg_data.get("campaigns", [])
            if _want("promotions"):
                static_res["promotions"] = mktg_data.get("promotions", [])
            if _want("advertisements"):
                static_res["advertisements"] = mktg_data.get("advertisements", [])
            if _want("banners"):
                static_res["banners"] = mktg_data.get("banners", [])
            if _want("profile_fields"):
                pf = mktg_data.get("profile_fields", [])
                static_res["profile_fields"] = pf
                static_res["profile_editable_fields"] = [f["key"] for f in pf if f["is_editable"]]
                static_res["profile_locked_fields"] = [f["key"] for f in pf if not f["is_editable"]]
            if _want("registration_fields"):
                static_res["registration_fields"] = reg_data.get("registration_fields", [])
            return static_res

        phone_or_keyword = str(user_id or data.get("phone") or data.get("contact") or kwargs.get("contact") or "").strip()

        if not phone_or_keyword:

            return {"status": "error", "message": "user_id (phone number or email) is required to check availability."}

        # Identity Link Mapping: Check if incoming phone is an alias for a registered member account
        phone_alias = cache_manager.get_phone_alias(phone_or_keyword)
        if phone_alias and phone_alias != phone_or_keyword:
            logger.info(f"Identity Link: Resolved sender {phone_or_keyword} -> registered member {phone_alias}")
            phone_or_keyword = phone_alias



        # Always fetch fresh member data from CRM (no 3-minute stale cache)
        epoch = cache_manager.get_session_epoch(phone_or_keyword)

        # G1: Identity cache (phone -> user_uid) per tenant (TTL: 60s without Redis, or 14400s with Redis)
        # Without Redis, multi-worker consistency requires a short TTL (60s) to avoid stale cross-worker mappings
        identity_ttl = 14400 if getattr(cache_manager, "_use_redis", False) else 60
        cached_uid = cache_manager.get(f"identity_map:{phone_or_keyword}")

        # G2: Trigger only the requested tenant-level enrichment concurrently alongside member identity lookup
        tenant_outlets_task = fetch_dynamic_crm_outlets(driver) if _want("outlets") else _noop()
        tenant_marketing_task = _fetch_tenant_marketing_and_profile_schema(driver, profile_form_id=profile_form_id, include_set=include_set) if need_mktg else _noop()
        tenant_voucher_catalog_task = _fetch_voucher_catalog_map(driver) if _want("vouchers") else _noop()

        matched_user = None
        user_uid = cached_uid

        if user_uid:
            # We already have the user ID from the identity cache!
            pass
        else:
            # Cold identity lookup: Resolve user_id dynamically using resolver (supporting all 10,800+ legacy and new members via POST /search/user)
            user_uid = await resolve_user_id(phone_or_keyword, force_fresh=True)
            if user_uid:
                cache_manager.set(f"identity_map:{phone_or_keyword}", user_uid, ttl_seconds=identity_ttl)
                cache_manager.set(f"uid_map:{phone_or_keyword}", user_uid, ttl_seconds=300)
        if user_uid:
            # Member detected!
            is_degraded = False
            points = 0
            vouchers_count = 0
            stamps_count = 0
            stamps_target = int(driver.get_setting("stamp_target_count", 10))
            stamp_campaign_data = {}
            member_tier_name = ""
            recent_transactions = []
            membership_cards = []
            member_fullname = matched_user.get("fullname") or matched_user.get("name") if matched_user else ""
            raw_bday = str(matched_user.get("birthday") or "") if matched_user else ""
            member_state_code = matched_user.get("state_code") or "" if matched_user else ""
            member_contact = matched_user.get("contact") or phone_or_keyword if matched_user else phone_or_keyword
            wallet_balance = float(matched_user.get("balance") or 0.0) if matched_user else 0.0

            try:
                outlets_data = []
                mktg_data = {}
                vcat_map = {}
                # Parallel execution: only fetch requested member & tenant tasks!
                pt_task = driver.call_and_map("point_history", path_params={"user_id": user_uid}) if _want("points") else _noop()
                vc_task = driver.call_and_map("user_vouchers", path_params={"user_id": user_uid}) if _want("vouchers") else _noop()
                st_task = driver.call_and_map("stamp_card", query_params={"user_id": user_uid, "status": "available"}) if _want("stamps") else _noop()
                prof_task = driver.call_and_map("member_profile", path_params={"user_id": user_uid}) if (_want("member") or include_set is None) else _noop()
                tx_task = driver.call_and_map("spend_history", path_params={"user_id": user_uid}) if _want("transactions") else _noop()
                card_task = driver.call_and_map("member_card", path_params={"user_id": user_uid}) if _want("cards") else _noop()

                pt_res, vc_res, st_res, prof_res, tx_res, card_res, outlets_data, mktg_data, vcat_map = await asyncio.wait_for(
                    asyncio.gather(
                        pt_task, vc_task, st_task, prof_task, tx_task, card_task,
                        tenant_outlets_task, tenant_marketing_task, tenant_voucher_catalog_task,
                        return_exceptions=True
                    ),
                    timeout=8.0
                )
                if not isinstance(vcat_map, dict):
                    vcat_map = {}

                if _want("points"):
                    if isinstance(pt_res, dict):
                        points = int(pt_res.get("balance") or 0)
                    elif isinstance(pt_res, Exception) or (isinstance(pt_res, dict) and pt_res.get("status") == "error"):
                        points = None
                        is_degraded = True
                        logger.warning(f"point_history call failed or timed out for user {user_uid}: {pt_res}")

                active_vouchers_list = []
                expired_vouchers_list = []
                if _want("vouchers"):
                    if isinstance(vc_res, dict) and "records" in vc_res:
                        raw_v = vc_res.get("records", []) if isinstance(vc_res, dict) else []
                        for v in raw_v:
                            if isinstance(v, dict) and str(v.get("type", "")).strip().lower() != "stamp":
                                v_status = str(v.get("status", "")).strip().lower()
                                v_code = str(v.get("code") or v.get("voucher_code") or "").strip()
                                v_title = str(v.get("title") or v.get("name") or "Cash Voucher").strip()
                                v_val = str(v.get("value") or v.get("amount") or "1.00").strip()
                                v_exp = str(v.get("expires_at") or v.get("valid_to") or v.get("expiry_date") or "").strip()

                                v_rid = v.get("reward_id")
                                v_cid = v.get("campaign_id")
                            
                                cat_meta = vcat_map.get(v_rid, {}) if (v_rid and isinstance(vcat_map, dict)) else {}
                                v_desc = str(v.get("description") or cat_meta.get("description") or "").strip()
                                v_terms = str(v.get("terms") or cat_meta.get("terms") or "").strip()
                                v_min_spend = str(v.get("min_spend") or cat_meta.get("min_spend") or "").strip()

                                v_item = {
                                    "id": v.get("id"),
                                    "code": v_code,
                                    "title": v_title,
                                    "value": v_val,
                                    "expires_at": v_exp,
                                    "status": v_status,
                                    "reward_id": v_rid,
                                    "campaign_id": v_cid,
                                    "description": v_desc,
                                    "terms": v_terms,
                                    "min_spend": v_min_spend
                                }

                                if v_status in ("active", "valid", "available"):
                                    active_vouchers_list.append(v_item)
                                elif v_status in ("expired", "redeemed", "used", "voided", "inactive"):
                                    expired_vouchers_list.append(v_item)

                        vouchers_count = len(active_vouchers_list)
                    else:
                        vouchers_count = None
                        is_degraded = True
                        logger.warning(f"user_vouchers call failed or timed out for user {user_uid}: {vc_res}")

                if _want("stamps"):
                    if isinstance(st_res, dict) and ("stamps" in st_res or "_raw" in st_res):
                        raw_s = st_res.get("stamps", []) if isinstance(st_res, dict) else []
                        raw_rewards = st_res.get("_raw", {}).get("rewards", {}) if isinstance(st_res.get("_raw"), dict) else {}
                        total_st = raw_rewards.get("total")
                        if isinstance(total_st, int):
                            stamps_count = total_st
                        elif isinstance(raw_s, list):
                            stamps_count = len(raw_s)

                        if isinstance(raw_s, list) and raw_s:
                            first_st = raw_s[0]
                            if isinstance(first_st, dict):
                                fn = first_st.get("filename")
                                img_src = f"https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/{fn}" if fn else None
                                camp_nm = first_st.get("campaign_name") or first_st.get("title") or "Stamp Campaign"
                                st_title = first_st.get("title") or "Collect Stamps"
                                st_subtitle = first_st.get("subtitle") or ""
                                st_desc = first_st.get("description") or ""

                                # Dynamically resolve active type='stamp' campaign from CRM
                                try:
                                    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
                                    _now_myt = (_dt.now(_tz.utc) + _td(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
                                    c_search = await driver.call_endpoint("campaign_search", query_params={"type": "stamp"})
                                    c_list = c_search.get("campaigns", {}).get("data", []) if isinstance(c_search, dict) else []
                                    matched_c = next(
                                        (
                                            c for c in c_list
                                            if isinstance(c, dict)
                                            and str(c.get("status") or "").strip().lower() in ("published", "active", "true", "1")
                                            and (not str(c.get("expire") or "").strip() or str(c.get("expire")).strip() >= _now_myt)
                                        ),
                                        c_list[0] if c_list else None,
                                    )

                                    if matched_c and matched_c.get("id"):
                                        if matched_c.get("name"):
                                            camp_nm = str(matched_c["name"]).strip()
                                        cd_res = await driver.call_endpoint("campaign_details", path_params={"campaign_id": matched_c["id"]})
                                        cd_info = cd_res.get("campaign", {}) if isinstance(cd_res, dict) else {}
                                        if cd_info.get("name"):
                                            camp_nm = str(cd_info["name"]).strip()
                                        if cd_info.get("image"):
                                            img_src = cd_info["image"]
                                        if cd_info.get("title"):
                                            st_title = cd_info["title"]
                                        if cd_info.get("subtitle"):
                                            st_subtitle = cd_info["subtitle"]
                                        if cd_info.get("content") or cd_info.get("description"):
                                            st_desc = str(cd_info.get("content") or cd_info.get("description") or "").strip()

                                        # Only use trigger_value as stamp target if this is NOT a point-redemption campaign
                                        if str(cd_info.get("claim_type") or matched_c.get("claim_type") or "").lower() != "point":
                                            trig_val = cd_info.get("trigger_value") or matched_c.get("trigger_value")
                                            if trig_val is not None:
                                                try:
                                                    tv_float = float(trig_val)
                                                    if tv_float > 0:
                                                        stamps_target = int(tv_float)
                                                except (ValueError, TypeError):
                                                    pass

                                        # 2. Secondary fallback: Regex scan on subtitle / title / content (skip for point-redemption campaigns)
                                        if str(cd_info.get("claim_type") or matched_c.get("claim_type") or "").lower() != "point" and (not stamps_target or stamps_target == 10):
                                            for target_cand in [st_subtitle, st_title, cd_info.get("content", "")]:
                                                if target_cand:
                                                    m_t = re.search(r'(?:collect|reach|target|of)\s*(\d+)\s*stamp', str(target_cand), re.I)
                                                    if m_t:
                                                        stamps_target = int(m_t.group(1))
                                                        break
                                                    m_t2 = re.search(r'(\d+)\s*stamp', str(target_cand), re.I)
                                                    if m_t2:
                                                        stamps_target = int(m_t2.group(1))
                                                        break
                                except Exception as ex_camp:
                                    logger.warning(f"Could not resolve dynamic campaign details for stamp card: {ex_camp}")

                                stamp_campaign_data = {
                                    "campaign_name": camp_nm,
                                    "title": st_title,
                                    "subtitle": st_subtitle,
                                    "description": st_desc,
                                    "image_url": img_src,
                                    "reward_id": first_st.get("reward_id"),
                                    "post_id": first_st.get("post_id"),
                                    "expires_at": first_st.get("expires_at"),
                                    "target_stamps": stamps_target
                                }
                    else:
                        stamps_count = None
                        is_degraded = True
                        logger.warning(f"stamp_card call failed or timed out for user {user_uid}: {st_res}")

                if isinstance(prof_res, dict):
                    member_tier_name = str(prof_res.get("tier_name") or prof_res.get("tier") or "").strip()
                    if not member_fullname:
                        member_fullname = prof_res.get("fullname") or prof_res.get("name") or ""
                    if not raw_bday:
                        raw_bday = str(prof_res.get("birthday") or "")
                    if not member_state_code:
                        member_state_code = prof_res.get("state_code") or ""
                    if not wallet_balance and prof_res.get("balance"):
                        wallet_balance = float(prof_res.get("balance") or 0.0)

                if isinstance(tx_res, dict):
                    raw_tx = tx_res.get("records", []) if isinstance(tx_res.get("records"), list) else []
                    for t in raw_tx[:5]:
                        if isinstance(t, dict):
                            recent_transactions.append({
                                "date": str(t.get("created_at") or "")[:16],
                                "type": str(t.get("type") or "transaction"),
                                "status": str(t.get("status") or ""),
                                "message": str(t.get("message") or t.get("description") or "Top-up / Spend"),
                                "amount": str(t.get("amount") or t.get("credit") or "")
                            })

                if isinstance(card_res, dict):
                    raw_cards = card_res.get("_raw", {}).get("cards", {}).get("data", []) or card_res.get("cards", []) or []
                    for c in raw_cards:
                        if isinstance(c, dict):
                            membership_cards.append({
                                "id": c.get("id"),
                                "name": c.get("name") or "Membership Card",
                                "number": c.get("number") or "",
                                "expiry": c.get("expiry") or "Lifetime",
                                "status": str(c.get("status") or "active").lower()
                            })
            except Exception as e:
                logger.warning(f"Error in member enrichment gather: {e}")
                outlets_data = []
                mktg_data = {}
                vcat_map = {}

            if not isinstance(outlets_data, list):
                outlets_data = []
            mktg_data = mktg_data if isinstance(mktg_data, dict) else {}
            camps_list = mktg_data.get("campaigns", [])
            promos_list = mktg_data.get("promotions", [])
            ads_list = mktg_data.get("advertisements", [])
            banners_list = mktg_data.get("banners", [])
            profile_fields = mktg_data.get("profile_fields", [])

            brand_name = mktg_data.get("merchant_name") or driver.get_setting("brand_name", "Loyalty")
            currency = driver.get_setting("currency", "RM")
            rebate_ratio = float(driver.get_setting("points_to_cash_ratio", 0.01))
            rebate_val = f"{currency} {round(float(points) * rebate_ratio, 2):.2f}" if points is not None else None

            bday_month = None
            if len(raw_bday) >= 7 and "-" in raw_bday:
                try:
                    parts = raw_bday.split("-")
                    bday_month = int(parts[1])
                except Exception:
                    pass

            allowed_hosts = driver.get_setting("allowed_media_hosts", ["app360.my", "digitaloceanspaces.com", "cloudinary.com"])
            brand_config = {
                "brand_name": brand_name,
                "currency": currency,
                "allowed_media_hosts": allowed_hosts
            }
            brand_urls = _extract_brand_urls(driver)

            result_obj = {
                "status": "already_registered",
                "is_available": False,
                "degraded": is_degraded,
                "brand_name": brand_name,
                "brand_config": brand_config,
                "user_id": user_uid,
                "member_name": member_fullname or "Member",
                "birthday": raw_bday or None,
                "birthday_month": bday_month,
                "state": STATE_CODE_TO_NAME.get(str(member_state_code).upper(), member_state_code),
                "state_code": member_state_code,
                "contact": member_contact,
                "wallet_balance": wallet_balance,
                "wallet_balance_formatted": f"{currency} {wallet_balance:.2f}",
                "tier_name": member_tier_name,
                "outlets_page_url": brand_urls["outlets_page_url"],
                "campaigns_page_url": brand_urls["campaigns_page_url"],
                "promotions_page_url": brand_urls["promotions_page_url"],
                "has_pin": security_vault.has_pin(str(user_uid)),
                "is_locked": security_vault.is_locked(str(user_uid)).get("is_locked", False),
                "session_epoch": epoch,
                "message": f"Member is already registered under ID #{user_uid} ({member_fullname})."
            }
            if _want("points"):
                result_obj["point_balance"] = points
                result_obj["cash_rebate_value"] = rebate_val
            if _want("vouchers"):
                result_obj["vouchers_count"] = vouchers_count
                result_obj["active_vouchers"] = active_vouchers_list
                result_obj["expired_vouchers"] = expired_vouchers_list
            if _want("stamps"):
                result_obj["stamps"] = stamps_count
                result_obj["stamps_target"] = stamps_target
                result_obj["stamp_campaign"] = stamp_campaign_data
            if _want("transactions"):
                result_obj["recent_transactions"] = recent_transactions
            if _want("cards"):
                result_obj["membership_cards"] = membership_cards
            if _want("outlets"):
                result_obj["outlets"] = outlets_data
            if _want("campaigns"):
                result_obj["campaigns"] = camps_list
            if _want("promotions"):
                result_obj["promotions"] = promos_list
            if _want("advertisements"):
                result_obj["advertisements"] = ads_list
            if _want("banners"):
                result_obj["banners"] = banners_list
            if _want("profile_fields"):
                result_obj["profile_fields"] = profile_fields
                result_obj["profile_editable_fields"] = [f["key"] for f in profile_fields if f["is_editable"]]
                result_obj["profile_locked_fields"] = [f["key"] for f in profile_fields if not f["is_editable"]]
            return result_obj
        else:
            # Guest detected (Unregistered)
            reg_schema_task = _fetch_tenant_guest_registration_schema(driver, form_id=form_id) if _want("registration_fields") else _noop()
            try:
                outlets_data, mktg_data, reg_data = await asyncio.wait_for(
                    asyncio.gather(tenant_outlets_task, tenant_marketing_task, reg_schema_task, return_exceptions=True),
                    timeout=3.5
                )
            except Exception as _e:
                logger.error(f"Guest enrichment error: {_e}")
                outlets_data = []
                mktg_data = {}
                reg_data = {}

            if not isinstance(outlets_data, list):
                outlets_data = []
            mktg_data = mktg_data if isinstance(mktg_data, dict) else {}
            reg_data = reg_data if isinstance(reg_data, dict) else {}

            brand_name = mktg_data.get("merchant_name") or driver.get_setting("brand_name", "Loyalty")
            currency = driver.get_setting("currency", "RM")
            allowed_hosts = driver.get_setting("allowed_media_hosts", ["app360.my", "digitaloceanspaces.com", "cloudinary.com"])
            brand_config = {
                "brand_name": brand_name,
                "currency": currency,
                "allowed_media_hosts": allowed_hosts
            }
            brand_urls = _extract_brand_urls(driver)

            guest_obj: Dict[str, Any] = {
                "status": "available",
                "is_available": True,
                "brand_name": brand_name,
                "brand_config": brand_config,
                "contact": phone_or_keyword,
                "outlets_page_url": brand_urls["outlets_page_url"],
                "campaigns_page_url": brand_urls["campaigns_page_url"],
                "promotions_page_url": brand_urls["promotions_page_url"],
                "session_epoch": epoch,
                "message": f"Phone number/identifier '{phone_or_keyword}' is available for new registration."
            }
            if _want("outlets"):
                guest_obj["outlets"] = outlets_data
            if _want("campaigns"):
                guest_obj["campaigns"] = mktg_data.get("campaigns", [])
            if _want("promotions"):
                guest_obj["promotions"] = mktg_data.get("promotions", [])
            if _want("advertisements"):
                guest_obj["advertisements"] = mktg_data.get("advertisements", [])
            if _want("banners"):
                guest_obj["banners"] = mktg_data.get("banners", [])
            if _want("registration_fields"):
                guest_obj["registration_fields"] = reg_data.get("registration_fields", [])
            return guest_obj

    # Action 2: Dynamic Form Schema Retrieval

    elif action == "get_form":

        res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})

        columns = res.get("columns", []) if isinstance(res, dict) else []

        if not columns and isinstance(res, dict) and isinstance(res.get("form"), dict):

            columns = res["form"].get("columns", [])

        if not isinstance(columns, list):

            columns = []



        parsed_fields = []

        for f in columns:

            if not isinstance(f, dict):

                continue

            parsed_fields.append({

                "field_id": f.get("id"),

                "field_name": f.get("name") or f.get("title"),

                "field_key": f.get("prefill") or str(f.get("name", "")).lower().replace(" ", "_"),

                "type": f.get("type", "text"),

                "is_required": bool(f.get("required", 0)),

                "options": f.get("select_options") or None,

                "is_editable": bool(f.get("editable", 1))

            })



        return {
            "status": "success",
            "form_id": form_id,
            "form_title": res.get("form", {}).get("name", "Member Registration Form") if isinstance(res.get("form"), dict) else "Member Registration Form",
            "is_dynamic": True,
            "total_fields": len(parsed_fields),
            "required_fields_count": sum(1 for f in parsed_fields if f["is_required"]),
            "fields": parsed_fields,
            "instruction": "Prompt the user to supply these fields, then call action='register' with data."
        }

    # Action 2b: Compile or Sync CRM Form to Meta WhatsApp Flow
    elif action in ("compile_meta_flow", "sync_meta_flow"):
        res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})
        columns = res.get("columns", []) if isinstance(res, dict) else []
        if not isinstance(columns, list):
            columns = []
        form_title = res.get("form", {}).get("name", f"Form {form_id}") if isinstance(res.get("form"), dict) else f"Form {form_id}"
        brand_name = driver.get_setting("brand_name", "Loyalty")

        from app.services.whatsapp_flow_compiler import compile_crm_form_to_whatsapp_flow
        flow_json = compile_crm_form_to_whatsapp_flow(
            columns,
            brand_name=brand_name,
            form_title=str(data.get("form_title") or form_title),
            screen_id=str(data.get("screen_id") or f"FORM_{form_id}_SCREEN"),
            footer_label=str(data.get("footer_label") or "Submit"),
        )

        if action == "compile_meta_flow":
            return {
                "status": "success",
                "form_id": form_id,
                "form_title": form_title,
                "flow_json": flow_json
            }

        # sync_meta_flow: push compiled flow JSON to Meta Graph API
        flow_id = str(data.get("flow_id") or kwargs.get("flow_id") or os.getenv("META_FLOW_ID", "")).strip()
        meta_token = str(data.get("meta_token") or kwargs.get("meta_token") or os.getenv("META_WA_ACCESS_TOKEN", "")).strip()
        if not flow_id or not meta_token:
            return {
                "status": "error",
                "message": "flow_id and meta_token (or META_FLOW_ID / META_WA_ACCESS_TOKEN env vars) are required to sync to Meta.",
                "flow_json": flow_json
            }

        import httpx, json as json_mod
        url = f"https://graph.facebook.com/v21.0/{flow_id}/assets"
        files = {
            "name": (None, "flow.json"),
            "asset_type": (None, "FLOW_JSON"),
            "file": ("flow.json", json_mod.dumps(flow_json), "application/json")
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            mr = await client.post(url, headers={"Authorization": f"Bearer {meta_token}"}, files=files)
        return {
            "status": "success" if mr.status_code == 200 else "error",
            "http_status": mr.status_code,
            "flow_id": flow_id,
            "form_id": form_id,
            "meta_response": mr.json() if mr.headers.get("content-type", "").startswith("application/json") else mr.text
        }



    # Action 3: Customer Registration (100% Dynamic & Plug-and-Play)
    elif action == "register":
        # Pass through all incoming dynamic form fields
        reg_payload = dict(data) if data else {}
        for k, v in kwargs.items():
            if k not in ("action", "user_id", "form_id", "data"):
                reg_payload[k] = v

        contact = reg_payload.get("contact") or reg_payload.get("phone") or user_id
        if not contact:
            return _build_register_error(
                "MISSING_PHONE",
                "Phone number is required to register.",
                "missing_contact",
            )

        # Normalize contact format using tenant's calling code (default '60')
        default_calling_code = str(driver.get_setting("calling_code", "60")).replace("+", "").strip()
        contact = str(contact).replace("-", "").replace(" ", "").replace("+", "").strip()
        if contact.startswith("0"):
            contact = default_calling_code + contact[1:]
        elif not contact.startswith(default_calling_code) and len(contact) <= 10:
            contact = default_calling_code + contact
        reg_payload["contact"] = contact

        # Dynamic password check if password fields are provided
        raw_pwd = str(reg_payload.get("password") or reg_payload.get("pin") or "").strip()
        raw_pwd_confirm = str(reg_payload.get("password_confirm") or "").strip()
        if raw_pwd and raw_pwd_confirm and raw_pwd != raw_pwd_confirm:
            return _build_register_error(
                "PASSWORD_MISMATCH",
                "Password and Confirm Password do not match. Please ensure both passwords are identical.",
                "password_mismatch",
            )

        # Normalize gender if present
        if "gender" in reg_payload:
            raw_gender = str(reg_payload.get("gender") or "").strip().lower()
            reg_payload["gender"] = "female" if raw_gender in ("female", "f", "woman", "perempuan", "wanita", "女") else "male"

        # Normalize birthday to ISO format YYYY-MM-DD expected by CRM database
        if "birthday" in reg_payload and reg_payload["birthday"]:
            raw_bday = str(reg_payload["birthday"]).strip()
            # If provided in DD/MM/YYYY or DD-MM-YYYY format, convert to YYYY-MM-DD
            if "/" in raw_bday or "-" in raw_bday:
                parts = raw_bday.replace("/", "-").split("-")
                if len(parts) == 3 and len(parts[0]) <= 2 and len(parts[2]) == 4:
                    reg_payload["birthday"] = f"{parts[2]}-{int(parts[1]):02d}-{int(parts[0]):02d}"
                elif len(parts) == 3 and len(parts[0]) == 4:
                    reg_payload["birthday"] = f"{parts[0]}-{int(parts[1]):02d}-{int(parts[2]):02d}"

        # Normalize state if present
        input_state = str(reg_payload.get("state") or reg_payload.get("state_code") or "").strip()
        if input_state:
            normalized_code = MALAYSIA_STATES.get(input_state.lower()) or input_state.upper()
            reg_payload["state_code"] = normalized_code
            reg_payload["state"] = normalized_code

        # Map referral_code to referral_by if needed
        if "referral_code" in reg_payload and "referral_by" not in reg_payload:
            reg_payload["referral_by"] = str(reg_payload["referral_code"]).strip()

        # Send strictly the collected dynamic form fields to the CRM driver (allows CRM to assign standard Active card)
        try:
            res = await driver.call_endpoint("register_member", json_body=reg_payload)
        except Exception as exc:
            logger.error(f"Registration CRM call raised exception: {exc}")
            if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
                return _normalize_register_crm_error({"status": "error", "code": "TIMEOUT", "message": str(exc)})
            return _build_register_error(
                "CRM_UNAVAILABLE",
                "The loyalty system is temporarily unavailable. Please try again shortly.",
                str(exc),
            )

        is_success = (
            isinstance(res, dict)
            and res.get("status") != "error"
            and (res.get("code") == "000" or bool(res.get("user_id")) or res.get("status") == "success")
        )
        if is_success:
            data_obj = res.get("data") if isinstance(res.get("data"), dict) else {}
            new_uid = res.get("user_id") or res.get("id") or data_obj.get("user_id") or data_obj.get("id")

            # If a security PIN was provided, save it into the Security Vault
            pin_to_set = reg_payload.get("pin")
            if pin_to_set and new_uid:
                security_vault.set_pin(str(new_uid), str(pin_to_set), phone=reg_payload["contact"])

            # Invalidate both registered contact and sender phone (alias) immediately
            sender_phone = str(reg_payload.get("sender_phone") or reg_payload.get("senderPhone") or kwargs.get("sender_phone") or kwargs.get("senderPhone") or "").strip()
            cache_manager.delete(f"avail:{reg_payload['contact']}")
            cache_manager.delete(f"identity_map:{reg_payload['contact']}")
            if sender_phone:
                clean_s = sender_phone.replace("+", "").replace("-", "").replace(" ", "").strip()
                cache_manager.delete(f"avail:{clean_s}")
                cache_manager.delete(f"identity_map:{clean_s}")

            if new_uid:
                cache_manager.set(f"identity_map:{reg_payload['contact']}", str(new_uid), ttl_seconds=14400)
                cache_manager.set(f"uid_map:{reg_payload['contact']}", str(new_uid), ttl_seconds=300)
                if sender_phone:
                    clean_s = sender_phone.replace("+", "").replace("-", "").replace(" ", "").strip()
                    cache_manager.set(f"identity_map:{clean_s}", str(new_uid), ttl_seconds=14400)
                    cache_manager.set(f"uid_map:{clean_s}", str(new_uid), ttl_seconds=300)

                u_obj = res.get("user") if isinstance(res.get("user"), dict) else {}
                reg_secret = res.get("secret") or u_obj.get("secret") or data_obj.get("secret") or res.get("token")
                if reg_secret:
                    cache_manager.set(f"member_secret:{new_uid}", str(reg_secret), ttl_seconds=86400 * 30, tenant_id=driver.tenant_id)
                    try:
                        security_vault.store_member_secret(str(new_uid), str(reg_secret), phone=reg_payload["contact"])
                    except Exception as ex:
                        logger.warning(f"Could not persist member_secret on register for UID {new_uid}: {ex}")
                cache_manager.set_verified_session(tenant_id=driver.tenant_id, user_id=str(new_uid), sender_phone=sender_phone or reg_payload["contact"], ttl_seconds=600)
            else:
                cache_manager.delete(f"uid_map:{reg_payload['contact']}")
                if sender_phone:
                    clean_s = sender_phone.replace("+", "").replace("-", "").replace(" ", "").strip()
                    cache_manager.delete(f"uid_map:{clean_s}")

            # Identity Link Mapping: If WhatsApp sender phone differs from registered contact, bind them!
            if sender_phone and sender_phone != reg_payload["contact"]:
                clean_sender = sender_phone.replace("+", "").replace("-", "").replace(" ", "").strip()
                cache_manager.set_phone_alias(clean_sender, reg_payload["contact"])
                logger.info(f"Identity Link: Auto-linked sender {clean_sender} to newly registered member {reg_payload['contact']}")

            return {
                "status": "success",
                "user_id": str(new_uid),
                "member_name": reg_payload.get("fullname") or reg_payload.get("name") or "New Member",
                "contact": reg_payload["contact"],
                "message": f"Member registered successfully! User ID #{new_uid}.",
                "crm_response": res
            }

        return _normalize_register_crm_error(res)



    # Action 4: Profile Updates

    elif action == "update_profile":

        if not user_id:

            user_id = data.get("user_id") or data.get("contact") or kwargs.get("contact")

        if not user_id:

            return {"status": "error", "message": "user_id is required to update member profile."}

        # Tier 3 write action: force fresh resolution directly from CRM
        uid = await resolve_user_id(user_id, force_fresh=True)

        if not uid:

            return {"status": "error", "message": f"Member '{user_id}' not found in CRM."}



        # Oasis CRM requires userid as an HTTP header

        headers = {"userid": str(uid)}

        # Support both nested data (data: {fullname: ...}) and flat kwargs (fullname: ...)

        update_payload = dict(data) if data else {}

        for k, v in kwargs.items():

            if k not in ("action", "user_id", "form_id", "data"):

                update_payload[k] = v



        # Normalize state if provided as name (e.g. 'Perak' -> 'MY-08')

        input_state = str(update_payload.get("state") or update_payload.get("state_code") or "").strip()

        if input_state:

            normalized_code = MALAYSIA_STATES.get(input_state.lower()) or input_state

            update_payload["state_code"] = normalized_code

            update_payload["state"] = normalized_code



        # Dynamic CRM editability enforcement
        profile_form_id = driver.get_setting("profile_form_id", 2)
        try:
            pf_res = await driver.call_and_map("dynamic_form", path_params={"form_id": profile_form_id})
            cols = pf_res.get("columns", []) if isinstance(pf_res, dict) else []
            if not cols and isinstance(pf_res, dict):
                cols = pf_res.get("form", {}).get("columns", [])
            for col in cols:
                if not isinstance(col, dict):
                    continue
                pk = col.get("prefill") or str(col.get("name", "")).lower().replace(" ", "_")
                is_ed = bool(col.get("editable", 1))
                if not is_ed:
                    # Check if incoming update attempts to modify this locked field
                    if pk in update_payload or (pk == "birthday" and ("birthday" in update_payload or "dob" in update_payload)) or (pk == "contact" and ("contact" in update_payload or "phone" in update_payload)):
                        field_name = col.get("name") or pk
                        return {
                            "status": "error",
                            "user_id": uid,
                            "message": f"'{field_name}' is configured as a non-editable field in the CRM profile rules.",
                            "instruction": f"Inform the customer that {field_name} is locked in the CRM and cannot be modified online."
                        }
        except Exception as e:
            logger.warning(f"Failed to verify dynamic form editability: {e}")

        res = await driver.call_endpoint("update_member", json_body=update_payload, custom_headers=headers)

        if isinstance(res, dict) and res.get("code") == "000":

            # Invalidate cached availability & identity
            cache_manager.delete(f"avail:{uid}")
            cache_manager.delete(f"avail:{user_id}")
            cache_manager.delete(f"identity_map:{uid}")
            cache_manager.delete(f"identity_map:{user_id}")
            if "contact" in update_payload:
                cache_manager.delete(f"avail:{update_payload['contact']}")
                cache_manager.delete(f"identity_map:{update_payload['contact']}")

            try:
                from app.api.routes import invalidate_user_media_cache
                invalidate_user_media_cache(uid)
                invalidate_user_media_cache(user_id)
                if "contact" in update_payload:
                    invalidate_user_media_cache(update_payload["contact"])
            except Exception:
                pass

            # LIVE READ-AFTER-WRITE VERIFICATION DIRECTLY FROM CRM
            verify_res = await driver.call_and_map("member_profile", path_params={"user_id": str(uid)})
            verified_name = verify_res.get("fullname") if isinstance(verify_res, dict) else None
            verified_state = verify_res.get("state_code") if isinstance(verify_res, dict) else None
            verified_bday = verify_res.get("birthday") if isinstance(verify_res, dict) else None

            # Verify that requested fields actually persisted in CRM
            is_verified = True
            mismatch_field = None
            if update_payload.get("fullname") and verified_name != update_payload.get("fullname"):
                is_verified = False
                mismatch_field = "Full Name"
            if update_payload.get("state_code") and verified_state != update_payload.get("state_code"):
                is_verified = False
                mismatch_field = "State"
            if update_payload.get("birthday") and str(verified_bday)[:10] != str(update_payload.get("birthday"))[:10]:
                is_verified = False
                mismatch_field = "Birthday"

            if not is_verified:
                return {
                    "status": "error",
                    "user_id": uid,
                    "message": f"CRM verification failed: {mismatch_field} was not saved by CRM.",
                    "crm_response": res,
                    "verified_profile": verify_res
                }

            final_name = verified_name or update_payload.get("fullname")
            final_bday = verified_bday or update_payload.get("birthday")
            final_state = STATE_CODE_TO_NAME.get(str(verified_state or update_payload.get("state_code") or "").upper()) or verified_state

            return {

                "status": "success",

                "user_id": uid,

                "message": f"Profile updated and verified in CRM for member #{uid}!",

                "updated_profile": res.get("user"),

                "latest_profile": {

                    "fullname": final_name,

                    "contact": verify_res.get("contact") or user_id,

                    "birthday": final_bday,

                    "state": final_state

                },

                "instruction": "PROFILE IS FULLY SAVED AND VERIFIED IN CRM! Output the success confirmation to customer with these exact latest_profile fields right now."

            }

        else:

            return {

                "status": "error",

                "user_id": uid,

                "message": res.get("message") if isinstance(res, dict) else "Profile update failed at CRM.",

                "crm_response": res

            }



    # Action 6: Submit Customer Support Ticket / Feedback (Form #113)
    elif action in ("submit_ticket", "submit_feedback", "support_ticket"):
        phone = str(user_id or data.get("phone") or data.get("contact") or kwargs.get("contact") or "").strip()
        topic_id = str(data.get("topic_id") or kwargs.get("topic_id") or "0")
        message_text = str(data.get("message") or kwargs.get("message") or "").strip()
        email = str(data.get("email") or kwargs.get("email") or "").strip()
        attachment_url = data.get("attachment_url") or kwargs.get("attachment_url") or None

        if not message_text:
            return {"status": "error", "message": "Ticket message is required."}

        from app.services.crm_ticket_service import submit_support_ticket
        try:
            res = submit_support_ticket(
                phone=phone,
                topic_id=topic_id,
                message_text=message_text,
                email=email,
                attachment_url=attachment_url
            )
            if res.get("code") == "000" or res.get("message") == "success":
                return {
                    "status": "success",
                    "form_id": 113,
                    "topic_id": topic_id,
                    "phone": phone,
                    "message": "Support ticket submitted successfully to CRM.",
                    "crm_response": res
                }
            else:
                return {
                    "status": "error",
                    "message": res.get("message") or "Failed to submit support ticket to CRM.",
                    "crm_response": res
                }
        except Exception as e:
            logger.error(f"Error submitting support ticket to CRM: {e}", exc_info=True)
            return {"status": "error", "message": f"Server error: {str(e)}"}

    # Action 5: Wallet Topup Request

    elif action == "topup":
        return {"status": "error", "message": "Unknown tool/action: topup has been removed."}

        if not user_id:

            return {"status": "error", "message": "user_id is required for topup."}

        # Tier 3 write action: force fresh resolution directly from CRM
        uid = await resolve_user_id(user_id, force_fresh=True)

        if not uid:

            return {"status": "error", "message": f"Member '{user_id}' not found in CRM."}



        amount = data.get("amount")

        if not amount:

            return {"status": "error", "message": "'amount' must be provided inside 'data' dictionary."}



        res = await driver.call_endpoint("topup_wallet", path_params={"user_id": uid}, json_body={"user_id": uid, **data})

        return {

            "status": "success",

            "user_id": uid,

            "message": f"Top-up initiated for RM {amount}.",

            "crm_response": res

        }



        # Action 5: Verify Member Password
    elif action == "verify_password":
        contact = str(user_id or data.get("contact") or data.get("phone") or kwargs.get("contact") or "").strip()
        password = str(data.get("password") or kwargs.get("password") or "").strip()
        if not contact or not password:
            return {"status": "error", "verified": False, "message": "Both contact and password are required to verify."}
        
        clean_contact = contact.replace("+", "").replace("-", "").replace(" ", "").strip()
        if clean_contact.startswith("0"):
            clean_contact = "60" + clean_contact[1:]

        uid = await resolve_user_id(clean_contact, force_fresh=True)
        if not uid:
            return {"status": "wrong", "verified": False, "message": "Member account not found."}

        # Check brute-force lockout
        if cache_manager.is_password_locked(tenant_id=driver.tenant_id, user_id=uid, sender_phone=clean_contact):
            return {
                "status": "locked",
                "verified": False,
                "message": "Account temporarily locked due to multiple failed password attempts. Please try again in 15 minutes."
            }
        
        try:
            # Authenticate via mobile login endpoint which returns authentic dynamic member.secret
            import httpx
            from app.services.crm_ticket_service import generate_crm_token

            api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
            license_key = api_key
            path = "user/login/mobile"
            token = generate_crm_token(path, api_key)
            headers = {
                "Content-Type": "application/json",
                "license_key": license_key,
                "apikey": token,
                "token": token,
                "platform": "android",
                "App-Version": "4.4.23",
                "User-Agent": "Mozilla/5.0"
            }

            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    f"https://oasis.crm.app360.my/{path}",
                    headers=headers,
                    json={"mobile": clean_contact, "password": password}
                )
            try:
                res = resp.json()
            except Exception:
                res = {}

            if isinstance(res, dict) and str(res.get("code")) == "000":
                u_obj = res.get("user") if isinstance(res.get("user"), dict) else {}
                d_obj = res.get("data") if isinstance(res.get("data"), dict) else {}
                actual_uid = str(u_obj.get("id") or uid)
                member_secret = res.get("secret") or u_obj.get("secret") or d_obj.get("secret") or res.get("token")
                if member_secret:
                    cache_manager.set(f"member_secret:{actual_uid}", str(member_secret), ttl_seconds=86400 * 30, tenant_id=driver.tenant_id)
                    try:
                        security_vault.store_member_secret(actual_uid, str(member_secret), phone=clean_contact)
                        logger.info(f"Successfully stored authentic member_secret in vault for UID {actual_uid}")
                    except Exception as ex:
                        logger.warning(f"Could not persist member_secret to security_vault: {ex}")

                cache_manager.reset_failed_password_attempts(tenant_id=driver.tenant_id, user_id=actual_uid, sender_phone=clean_contact)
                cache_manager.set_verified_session(tenant_id=driver.tenant_id, user_id=actual_uid, sender_phone=clean_contact, ttl_seconds=600)

                u_obj = res.get("user") or {}
                member_name = u_obj.get("fullname") or u_obj.get("name") or "Member"
                return {
                    "status": "success",
                    "verified": True,
                    "user_id": actual_uid,
                    "member_name": member_name,
                    "member_secret": str(member_secret or ""),
                    "message": "Login successful!"
                }
            else:
                logger.warning(f"verify_password CRM failed: HTTP {resp.status_code}, body={res}")
                attempts = cache_manager.record_failed_password_attempt(tenant_id=driver.tenant_id, user_id=uid, sender_phone=clean_contact)
                return {
                    "status": "wrong",
                    "verified": False,
                    "message": "Incorrect password. Please try again.",
                    "attempts_left": max(0, 5 - attempts),
                    "crm_status": resp.status_code,
                    "crm_code": str(res.get("code") or "") if isinstance(res, dict) else "",
                    "crm_message": str(res.get("message") or "") if isinstance(res, dict) else ""
                }
        except Exception as e:
            logger.error(f"verify_password error: {e}")
            return {"status": "error", "verified": False, "message": str(e)}

    elif action == "check_session":
        contact = str(user_id or data.get("contact") or data.get("phone") or kwargs.get("contact") or "").strip()
        secret = str(data.get("secret") or kwargs.get("secret") or "").strip()
        if not contact or not secret:
            return {"status": "error", "valid": False, "message": "contact and secret are required."}
        clean_contact = contact.replace("+", "").replace("-", "").replace(" ", "").strip()
        if clean_contact.startswith("0"):
            clean_contact = "60" + clean_contact[1:]
        uid = await resolve_user_id(clean_contact, force_fresh=False)
        if not uid:
            return {"status": "invalid_token", "valid": False, "message": "Member not found."}
        try:
            import httpx
            from app.services.crm_ticket_service import generate_crm_token
            path = "user/profile"
            api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
            api_tok = generate_crm_token(path, api_key)
            user_tok = generate_crm_token(path, secret)
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "license_key": api_key,
                "apikey": api_tok,
                "token": user_tok,
                "userid": str(uid),
                "platform": "android",
                "App-Version": "4.4.23",
                "User-Agent": "Mozilla/5.0"
            }
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(f"https://oasis.crm.app360.my/{path}", headers=headers)
            if resp.status_code == 200:
                body = resp.json()
                if str(body.get("code")) == "000":
                    return {"status": "success", "valid": True, "user_id": str(uid)}
                msg = str(body.get("message") or "")
                code_str = str(body.get("code") or "")
                if code_str in ("401", "403") or any(k in msg.lower() for k in ("token", "unauthorized", "expired", "login")):
                    return {"status": "invalid_token", "valid": False, "message": msg or "Invalid Token"}
                return {"status": "error", "valid": True, "message": msg or f"CRM code {code_str}"}
            if resp.status_code in (401, 403):
                return {"status": "invalid_token", "valid": False, "message": "Invalid Token"}
            return {"status": "error", "valid": True, "message": f"HTTP {resp.status_code}"}
        except Exception as e:
            logger.warning(f"check_session error: {e}")
            return {"status": "error", "valid": True, "message": str(e)}

    return {"status": "error", "message": f"Unknown action: '{action}'."}

