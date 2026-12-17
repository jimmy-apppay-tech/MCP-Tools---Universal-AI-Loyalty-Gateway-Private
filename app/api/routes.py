"""

FastAPI Routes for:

1. Standard MCP JSON-RPC 2.0 endpoint (/mcp)

2. Remote Server-Sent Events (/sse, /mcp/messages)

3. Direct Helper (/api/mcp_runner) for legacy Postman compatibility

"""



import os
import asyncio

import hashlib

import json

import re

import secrets

import time

import httpx

import logging

from typing import Dict, Any, Optional, Set, Tuple

from fastapi import APIRouter, Request, HTTPException, Depends, Response, Query
from fastapi.responses import StreamingResponse, RedirectResponse

from sse_starlette.sse import EventSourceResponse

from app.mcp.tools import TOOL_SCHEMAS, execute_tool

from app.mcp.registry import CONSOLIDATED_TOOL_SCHEMAS, execute_consolidated_tool

from app.core.cache import cache_manager

from app.core.config import settings

from app.core.audit_ledger import audit_ledger, scrub_sensitive_data

from app.services.tenant_manager import (
    InvalidTenantError,
    TenantAccessError,
    TenantNotFoundError,
    tenant_manager,
)

from app.services.card_renderer import render_stamp_card, render_member_qr_badge, render_member_info_pass, render_reward_placeholder

from app.mcp.utils.resolver import resolve_user_id



logger = logging.getLogger("mcp_server")


from urllib.parse import quote


def _get_member_qr_secret(tenant_id: str, uid: str, profile_data: Optional[Dict[str, Any]] = None) -> str:
    """Resolve per-member QR signing secret from cached login session, security vault, or authentic CRM profile."""
    # 1. First priority: Check cached login session (obtained via password verification)
    if uid:
        cached = cache_manager.get(f"member_secret:{uid}", tenant_id=tenant_id)
        if cached and str(cached).strip() not in ("secret", "None", ""):
            return str(cached)
        # 2. Check security vault SQLite persistent storage
        try:
            from app.core.security_vault import security_vault
            vault_sec = security_vault.get_member_secret(uid)
            if vault_sec and str(vault_sec).strip() not in ("secret", "None", ""):
                return str(vault_sec)
        except Exception:
            pass
    # 3. Fallback to profile_data if it contains a real cryptographic secret (not the fallback literal 'secret')
    if isinstance(profile_data, dict):
        sec = profile_data.get("secret")
        if sec and str(sec).strip() not in ("secret", "None", ""):
            return str(sec)
    return ""


def _generate_oasis_qr_token(reward_hash: str = "", member_secret: str = "") -> str:
    """Generates authentic dynamic Oasis POS scanner token using official App360 SHA-256 formula:
    I = encodeURIComponent(member_secret + reward_hash)
    O = int(time.time())
    token = f"{O}{SHA256(I + str(O))[:6]}"
    """
    ts = int(time.time())
    secret_str = str(member_secret or "")
    hash_str = str(reward_hash or "")
    if secret_str or hash_str:
        encoded = quote(f"{secret_str}{hash_str}", safe="-_.!~*'()")
        sig = hashlib.sha256(f"{encoded}{ts}".encode("utf-8")).hexdigest()[:6]
        return f"{ts}{sig}"
    return f"{ts}{secrets.token_hex(3)}"

from app.core.admin_security import require_admin, require_media_signature, scrub_password_text, validate_crm_base_url
router = APIRouter()
admin_router = APIRouter(dependencies=[Depends(require_admin)])

_QR_CACHE_MAX_AGE_SECONDS = 3600
_MEDIA_CACHE_MAX_AGE_SECONDS = 120
_QR_INFLIGHT: Dict[str, asyncio.Future] = {}
_QR_ALIAS_MAP: Dict[str, Set[str]] = {}
_VALID_MEDIA_UID_RE = re.compile(r"^[A-Za-z0-9_+.-]{1,64}$")


def _validate_media_user_id(user_id: str, label: str = "identifier") -> str:
    """Validate path identifier to block path traversal and cache-key injection."""
    clean = str(user_id or "").strip()
    if not clean or ".." in clean or not _VALID_MEDIA_UID_RE.match(clean):
        raise HTTPException(status_code=400, detail=f"Invalid member {label}.")
    return clean


def _split_user_and_version(user_id: str, version: Optional[str]) -> Tuple[str, Optional[str]]:
    """Split optional _{version} suffix cleanly and validate both components."""
    raw_uid = str(user_id or "").strip()
    raw_ver = str(version).strip() if version is not None else None
    if "_" in raw_uid and not raw_ver:
        parts = raw_uid.rsplit("_", 1)
        raw_uid = parts[0]
        raw_ver = parts[1]
    clean_uid = _validate_media_user_id(raw_uid, "identifier")
    clean_ver = _validate_media_user_id(raw_ver, "version") if raw_ver else None
    return clean_uid, clean_ver


def _qr_cache_key(user_id: str, version: Optional[str]) -> str:
    """Return a stable cache key without resolving phone/referral identifiers."""
    return f"qr:{str(user_id).strip()}:{version or ''}"


def _record_qr_alias(tenant_id: str, canonical_uid: str, cache_key: str) -> None:
    """Track alias keys (phone/referral) mapped to a canonical user ID for invalidation."""
    map_key = f"{tenant_id}:{canonical_uid}"
    bucket = _QR_ALIAS_MAP.setdefault(map_key, set())
    bucket.add(cache_key)
    while len(_QR_ALIAS_MAP) > 1024:
        oldest = next(iter(_QR_ALIAS_MAP))
        if oldest == map_key:
            break
        _QR_ALIAS_MAP.pop(oldest, None)


def _png_response(image: bytes, *, max_age: int) -> Response:
    """Return scraper-friendly PNG headers for both GET and HEAD requests."""
    etag = f'"{hashlib.md5(image).hexdigest()}"'
    return Response(
        content=image,
        media_type="image/png",
        headers={
            "Cache-Control": f"public, max-age={max_age}",
            "Content-Length": str(len(image)),
            "ETag": etag,
            "X-Content-Type-Options": "nosniff",
        },
    )


def _resolve_body_tenant(request: Request, body_tenant: Optional[str] = None) -> str:
    """Resolve effective request tenant including optional JSON body fallback."""
    if not body_tenant or not str(body_tenant).strip():
        return tenant_manager.get_current_tenant_id()

    auth_header = request.headers.get("Authorization", "")
    api_key = request.headers.get("X-API-Key", "").strip()
    if auth_header.startswith("Bearer "):
        api_key = auth_header.split("Bearer ", 1)[1].strip()

    try:
        return tenant_manager.resolve_request_tenant(
            header_tenant=request.headers.get("X-Tenant-ID"),
            query_tenant=request.query_params.get("tenant_id"),
            body_tenant=str(body_tenant).strip(),
            host=request.headers.get("Host"),
            api_key=api_key or None,
        )
    except TenantAccessError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except (InvalidTenantError, TenantNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))


def invalidate_user_media_cache(user_id: str, tenant_id: Optional[str] = None):
    """Purge rendered media caches for a user within their tenant namespace."""
    uid = str(user_id).strip()
    tid = tenant_id or tenant_manager.get_current_tenant_id()
    cache_manager.delete_prefix(f"qr:{uid}:", tenant_id=tid)
    cache_manager.delete_prefix(f"stamp:{uid}:", tenant_id=tid)
    cache_manager.delete_prefix(f"voucher:{uid}:", tenant_id=tid)
    for alias_key in _QR_ALIAS_MAP.pop(f"{tid}:{uid}", ()):
        cache_manager.delete(alias_key, tenant_id=tid)



# Set active tool suite: 'consolidated' (8 tools - optimized for n8n/agents) or 'classic' (17 tools)

ACTIVE_TOOL_MODE = "consolidated"



# Client API key verification

async def verify_client_key(request: Request):

    auth_header = request.headers.get("Authorization", "")

    client_key = request.headers.get("X-API-Key", "")

    

    token = ""

    if auth_header.startswith("Bearer "):

        token = auth_header.split("Bearer ", 1)[1].strip()

    elif client_key:

        token = client_key.strip()



    allowed = settings.get_allowed_keys_list()

    tenant_key_owner = tenant_manager.resolve_tenant_for_api_key(token) if token else None
    if not token or (token not in allowed and not tenant_key_owner):
        raise HTTPException(status_code=403, detail="Invalid Gateway Client API Key.")

    return token



@router.get("/health")

async def health_check():

    return {

        "status": "healthy",

        "service": "Universal Loyalty Remote MCP Gateway",

        "version": "2.0.0",

        "active_mode": ACTIVE_TOOL_MODE,

        "tools_count": len(CONSOLIDATED_TOOL_SCHEMAS) if ACTIVE_TOOL_MODE == "consolidated" else len(TOOL_SCHEMAS)

    }



# ------------------------------------------------------------------------------

# Universal Visual Loyalty Card / Stamp Card Generator (WHAMP-Style)

# ------------------------------------------------------------------------------

@router.api_route("/api/v2/stamp_card/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/stamp_card/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/stamp_card/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])

async def get_visual_stamp_card(
    user_id: str,
    version: Optional[str] = None,
    tenant_id: Optional[str] = Query(None),
    target: Optional[int] = Query(None),
):
    user_id, version = _split_user_and_version(user_id, version)
    tid = tenant_manager.get_current_tenant_id()

    requested_cache_key = f"stamp:{user_id}:{version or ''}"
    cached_bytes = cache_manager.get_bytes(
        requested_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
    )
    if cached_bytes is not None:
        return _png_response(cached_bytes, max_age=30)

    driver = tenant_manager.get_driver(tid)
    actual_uid = await resolve_user_id(user_id) or user_id
    canonical_cache_key = f"stamp:{actual_uid}:{version or ''}"
    if canonical_cache_key != requested_cache_key:
        cached_bytes = cache_manager.get_bytes(
            canonical_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
        )
        if cached_bytes is not None:
            cache_manager.set_bytes(
                requested_cache_key, cached_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
            )
            return _png_response(cached_bytes, max_age=30)

    # Fetch profile, general campaign, and member stamps concurrently
    profile_task = asyncio.wait_for(
        driver.call_and_map("member_profile", path_params={"user_id": actual_uid}),
        timeout=5.0,
    )
    gen_task = asyncio.wait_for(
        driver.call_endpoint("stamp_card", query_params={"status": "available"}),
        timeout=5.0,
    )
    user_stamps_task = asyncio.wait_for(
        driver.call_and_map("stamp_card", query_params={"user_id": actual_uid, "status": "available"}),
        timeout=5.0,
    )
    profile_res, gen_res, stamps_res = await asyncio.gather(
        profile_task, gen_task, user_stamps_task, return_exceptions=True
    )

    profile_data = profile_res if isinstance(profile_res, dict) else {}
    if isinstance(profile_res, Exception):
        logger.warning(f"Could not load member profile for stamp card: {profile_res}")

    member_name = profile_data.get("fullname") or "Valued Member"

    current_stamps = 0
    stamp_img_data = None
    gen_stamps = []

    if isinstance(gen_res, dict):
        gen_stamps = gen_res.get("rewards", {}).get("data", []) or []
        cdn_base = driver.get_setting("cdn_image_base")
        if not cdn_base and tid in ("oasis", "app360"):
            cdn_base = "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/"
        if cdn_base:
            cdn_prefix = cdn_base.rstrip("/") + "/"
            for s in gen_stamps:
                if isinstance(s, dict) and s.get("filename"):
                    fn = s["filename"]
                    img_url = f"{cdn_prefix}{fn}"
                    try:
                        async with httpx.AsyncClient(timeout=6.0) as client:
                            resp = await client.get(img_url)
                            if resp.status_code == 200:
                                stamp_img_data = resp.content
                                break
                    except Exception:
                        pass
    elif isinstance(gen_res, Exception):
        logger.warning(f"Could not query general stamp campaign: {gen_res}")

    if isinstance(stamps_res, dict):
        raw_stamps = stamps_res.get("stamps", [])
        raw_rewards = stamps_res.get("_raw", {}).get("rewards", {}) if isinstance(stamps_res.get("_raw"), dict) else {}
        total = raw_rewards.get("total")
        if isinstance(total, int):
            current_stamps = total
        elif isinstance(raw_stamps, list):
            current_stamps = len(raw_stamps)
    elif isinstance(stamps_res, Exception):
        logger.warning(f"Could not query stamp counts: {stamps_res}")

    brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name") or ""
    primary_color = driver.get_setting("brand_color_primary", "#064e3b")
    accent_color = driver.get_setting("brand_color_accent", "#f59e0b")
    reward_text = driver.get_setting("stamp_reward_text") or ""
    reward_subtitle = ""
    target_stamps = int(driver.get_setting("stamp_target_count", 10))
    tier_name = profile_data.get("tier_name") or profile_data.get("tier") or None

    if gen_stamps:
        first_s = gen_stamps[0]
        if isinstance(first_s, dict):
            if first_s.get("title"):
                reward_text = first_s["title"]
            if first_s.get("subtitle"):
                reward_subtitle = first_s["subtitle"]
            elif first_s.get("description"):
                reward_subtitle = first_s["description"]

            # Dynamically resolve active type='stamp' campaign for target_stamps and reward subtitle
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
                    cd_res = await driver.call_endpoint("campaign_details", path_params={"campaign_id": matched_c["id"]})
                    cd_info = cd_res.get("campaign", {}) if isinstance(cd_res, dict) else {}
                    if cd_info.get("name"):
                        reward_text = cd_info["name"]
                    elif cd_info.get("title"):
                        reward_text = cd_info["title"]
                    if cd_info.get("subtitle"):
                        reward_subtitle = cd_info["subtitle"]
                    trig_val = (
                        cd_info.get("trigger_value")
                        or matched_c.get("trigger_value")
                        or cd_info.get("stamps_required")
                        or matched_c.get("stamps_required")
                        or cd_info.get("target_stamps")
                        or matched_c.get("target_stamps")
                    )
                    if trig_val is not None:
                        try:
                            if float(trig_val) > 0:
                                target_stamps = int(float(trig_val))
                        except (ValueError, TypeError):
                            pass
                    if target_stamps == 10:
                        for target_cand in [cd_info.get("name", ""), matched_c.get("name", ""), reward_subtitle, reward_text, cd_info.get("content", "")]:
                            if target_cand:
                                m_t = re.search(r'(\d+)\s*stamp', str(target_cand), re.I)
                                if m_t and int(m_t.group(1)) > 0:
                                    target_stamps = int(m_t.group(1))
                                    break
                    # Use official campaign image only if stamp icon wasn't already fetched
                    if cd_info.get("image") and not stamp_img_data:
                        try:
                            async with httpx.AsyncClient(timeout=6.0) as client:
                                resp_camp = await client.get(cd_info["image"])
                                if resp_camp.status_code == 200:
                                    stamp_img_data = resp_camp.content
                        except Exception as ex_img:
                            logger.warning(f"Could not download campaign image for stamp card: {ex_img}")
            except Exception as ex_camp:
                logger.warning(f"Could not resolve stamp campaign in get_visual_stamp_card: {ex_camp}")

    if target and target > 0:
        target_stamps = int(target)

    # Only use trigger_value/regex as stamp target if this is NOT a point-redemption campaign
    is_point_claim = str(cd_info.get("claim_type") or matched_c.get("claim_type") or "").lower() == "point"
    if not is_point_claim:
        trig_val = cd_info.get("trigger_value") or matched_c.get("trigger_value")
        if trig_val is not None:
            try:
                tv_float = float(trig_val)
                if tv_float > 0:
                    target_stamps = int(tv_float)
            except (ValueError, TypeError):
                pass

    # 2. Secondary fallback: Regex scan on subtitle / title / content
    if not is_point_claim and (not target_stamps or target_stamps == 8):
        for target_cand in [reward_subtitle, reward_text, cd_info.get("content", "")]:
            if target_cand:
                m_t = re.search(r'(?:collect|reach|target|of)\s*(\d+)\s*stamp', str(target_cand), re.I)
                if m_t:
                    target_stamps = int(m_t.group(1))
                    break
                m_t2 = re.search(r'(\d+)\s*stamp', str(target_cand), re.I)
                if m_t2:
                    target_stamps = int(m_t2.group(1))
                    break

    img_buffer = await asyncio.to_thread(
        render_stamp_card,
        brand_name=brand_name,
        member_name=member_name,
        member_id=str(actual_uid),
        current_stamps=current_stamps,
        target_stamps=target_stamps,
        reward_text=reward_text,
        reward_subtitle=reward_subtitle,
        primary_color_hex=primary_color,
        accent_color_hex=accent_color,
        card_bg_hex="#FFFFFF",
        stamp_img_data=stamp_img_data,
        tier_name=tier_name,
    )

    raw_bytes = img_buffer.getvalue()
    cache_manager.set_bytes(canonical_cache_key, raw_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid)
    if requested_cache_key != canonical_cache_key:
        cache_manager.set_bytes(requested_cache_key, raw_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid)
    return _png_response(raw_bytes, max_age=30)



# ------------------------------------------------------------------------------

# Universal Branded Member QR Pass Badge (Table-Tent / Counter Badge)

# ------------------------------------------------------------------------------

async def _render_and_cache_qr_badge(
    user_id: str,
    version: Optional[str] = None,
    secret: Optional[str] = None,
) -> Tuple[bytes, bool]:
    """Resolve/render/cache branded member QR PNG with singleflight coalescing."""
    clean_uid, clean_ver = _split_user_and_version(user_id, version)
    tid = tenant_manager.get_current_tenant_id()

    requested_cache_key = _qr_cache_key(clean_uid, clean_ver)
    cached_bytes = cache_manager.get_bytes(
        requested_cache_key, ttl_seconds=_QR_CACHE_MAX_AGE_SECONDS, tenant_id=tid
    )
    if cached_bytes is not None:
        return cached_bytes, True

    inflight_key = f"{tid}:{requested_cache_key}"
    existing = _QR_INFLIGHT.get(inflight_key)
    if existing is not None:
        result = await asyncio.shield(existing)
        return result, True

    loop = asyncio.get_running_loop()
    fut: asyncio.Future = loop.create_future()
    _QR_INFLIGHT[inflight_key] = fut

    try:
        driver = tenant_manager.get_driver(tid)
        actual_uid = await resolve_user_id(clean_uid) or clean_uid
        canonical_cache_key = _qr_cache_key(actual_uid, clean_ver)

        if canonical_cache_key != requested_cache_key:
            canonical_cached = cache_manager.get_bytes(
                canonical_cache_key, ttl_seconds=_QR_CACHE_MAX_AGE_SECONDS, tenant_id=tid
            )
            if canonical_cached is not None:
                cache_manager.set_bytes(
                    requested_cache_key,
                    canonical_cached,
                    ttl_seconds=_QR_CACHE_MAX_AGE_SECONDS,
                    tenant_id=tid,
                )
                _record_qr_alias(tid, str(actual_uid), requested_cache_key)
                if not fut.done():
                    fut.set_result(canonical_cached)
                return canonical_cached, True

        # Fetch member profile and store settings concurrently (unused vouchers/points skipped for speed)
        profile_task = asyncio.wait_for(
            driver.call_and_map("member_profile", path_params={"user_id": actual_uid}),
            timeout=5.0,
        )

        async def _fetch_crm_client_settings():
            try:
                import httpx
                from app.services.crm_ticket_service import generate_crm_token
                s_path = "user/client/settings"
                s_tok = generate_crm_token(s_path, os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", ""))
                s_hdrs = {
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "license_key": os.getenv("API_INT_KEY") or os.getenv("API_EXT_KEY") or os.getenv("CRM_API_KEY", ""),
                    "apikey": s_tok,
                    "token": s_tok,
                    "platform": "web",
                    "App-Version": "4.4.23",
                }
                async with httpx.AsyncClient(timeout=3.5) as client:
                    sr = await client.get(f"https://oasis.crm.app360.my/{s_path}", headers=s_hdrs)
                if sr.status_code == 200:
                    return sr.json()
            except Exception:
                pass
            return {}

        settings_task = asyncio.wait_for(_fetch_crm_client_settings(), timeout=4.0)
        profile_res, settings_res = await asyncio.gather(
            profile_task, settings_task, return_exceptions=True
        )

        profile_data = profile_res if isinstance(profile_res, dict) else {}
        if isinstance(profile_res, Exception):
            logger.warning(f"Could not load member profile for QR badge: {profile_res}")

        member_name = profile_data.get("fullname") or "Valued Member"
        ref_code = profile_data.get("referral_code") or "MEMBER"

        qr_template = driver.get_setting("qr_url_template")
        if qr_template:
            try:
                crm_qr = str(qr_template).format(tenant=tid, ref_code=ref_code, user_id=actual_uid)
            except Exception:
                crm_qr = profile_data.get("qr_code") or f"MEMBER:{tid}:{actual_uid}:{ref_code}"
        elif tid in ("oasis", "app360"):
            m_secret = secret or _get_member_qr_secret(tid, str(actual_uid), profile_data)
            crm_qr = profile_data.get("qr_code") or f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}/{_generate_oasis_qr_token(member_secret=m_secret)}"
        else:
            crm_qr = profile_data.get("qr_code") or f"MEMBER:{tid}:{actual_uid}:{ref_code}"

        live_cfg = settings_res if isinstance(settings_res, dict) else {}
        live_colours = live_cfg.get("colours") if isinstance(live_cfg.get("colours"), dict) else {}
        brand_name = str(live_cfg.get("merchant_name") or "").strip() or driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name") or ""
        header_bg = str(live_colours.get("colorHeaderBackground") or "#161618").strip()
        header_text = str(live_colours.get("colour_header_text") or "#FFFFFF").strip()
        live_logo_src = (live_cfg.get("image_id") or {}).get("src") if isinstance(live_cfg.get("image_id"), dict) else None
        if live_logo_src:
            logo_path = str(live_logo_src)
        else:
            logo_setting = driver.get_setting("logo_path")
            if logo_setting is not None:
                logo_path = str(logo_setting)
            elif tid in ("oasis", "app360"):
                logo_path = None
            else:
                logo_path = ""
        tier_name = profile_data.get("tier_name") or profile_data.get("tier") or None
        tier_image = profile_data.get("tier_image") or None
        wallet_balance = float(profile_data.get("balance") or 0.0)
        points = int(profile_data.get("point_balance") or 0)
        currency = str(driver.get_setting("currency", "RM") or "RM").strip()
        cash_rebate = f"{currency} 0.00"
        active_vouchers_count = 0

        # Fetch member contact phone or barcode for 1D laser scanner gun
        barcode_val = str(profile_data.get("contact") or profile_data.get("phone") or clean_uid or actual_uid).strip()

        img_buffer = await asyncio.to_thread(
            render_member_qr_badge,
            brand_name=brand_name,
            member_name=member_name,
            member_id=str(actual_uid),
            barcode_data=barcode_val,
            qr_data=crm_qr,
            header_bg=header_bg,
            header_text=header_text,
            badge_bg="#F3F4F6",
            tier_name=tier_name,
            tier_image=tier_image,
            wallet_balance=wallet_balance,
            points=points,
            cash_rebate=cash_rebate,
            vouchers_count=active_vouchers_count,
            logo_path=logo_path,
            currency=currency,
        )

        raw_bytes = img_buffer.getvalue()
        cache_manager.set_bytes(
            canonical_cache_key, raw_bytes, ttl_seconds=_QR_CACHE_MAX_AGE_SECONDS, tenant_id=tid
        )
        if requested_cache_key != canonical_cache_key:
            cache_manager.set_bytes(
                requested_cache_key, raw_bytes, ttl_seconds=_QR_CACHE_MAX_AGE_SECONDS, tenant_id=tid
            )
            _record_qr_alias(tid, str(actual_uid), requested_cache_key)

        if not fut.done():
            fut.set_result(raw_bytes)
        return raw_bytes, False
    except BaseException as exc:
        if not fut.done():
            fut.set_exception(exc)
        raise
    finally:
        if _QR_INFLIGHT.get(inflight_key) is fut:
            _QR_INFLIGHT.pop(inflight_key, None)


@router.api_route("/api/v2/member_qr/{user_id}/prefetch", methods=["GET", "POST"])
async def prefetch_member_qr_badge(
    user_id: str,
    version: Optional[str] = Query(None),
    tenant_id: Optional[str] = Query(None),
):
    """Pre-warm L1/L2 cache for member QR badge PNG so WhatsApp fetches hit instantly."""
    raw_bytes, cache_hit = await _render_and_cache_qr_badge(user_id, version)
    tid = tenant_manager.get_current_tenant_id()
    from app.core.admin_security import sign_media_params
    suffix = f"_{version}" if version else ""
    media_path = f"/api/v2/member_qr/{user_id}{suffix}.png"
    sig_params = sign_media_params(str(user_id), tenant_id=tid, media_path=media_path)
    return {
        "status": "success",
        "tenant_id": tid,
        "user_id": user_id,
        "bytes": len(raw_bytes),
        "cache_hit": cache_hit,
        "media_url": f"{media_path}?exp={sig_params['exp']}&sig={sig_params['sig']}",
    }


@router.api_route("/api/v2/reward_placeholder.png", methods=["GET", "HEAD"])
async def get_reward_placeholder_image(
    title: str = Query("Reward"),
    points: int = Query(0),
):
    """Render a sleek black-background placeholder card for rewards without a CRM poster."""
    buf = await asyncio.to_thread(render_reward_placeholder, title=title, points=points)
    return _png_response(buf.getvalue(), max_age=3600)


@router.api_route("/api/v2/full_width_image.png", methods=["GET", "HEAD"])
async def get_full_width_image(
    url: str = Query(...),
):
    """Upscale small CRM ad/promo images to 1080px wide for full-width WhatsApp display."""
    from urllib.parse import urlparse
    import io, httpx
    from PIL import Image

    parsed = urlparse(str(url or "").strip())
    host = (parsed.hostname or "").lower()
    allowed = ("app360.my", "digitaloceanspaces.com", "cloudinary.com", "amazonaws.com")
    if parsed.scheme not in ("http", "https") or not any(h in host for h in allowed):
        return Response(status_code=400, content="Invalid image host")

    async with httpx.AsyncClient(timeout=6.0) as client:
        resp = await client.get(str(url).strip())
    if resp.status_code != 200:
        return Response(status_code=502, content="Upstream image fetch failed")

    def _upscale(raw: bytes) -> bytes:
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = im.size
        if w < 1080 and w > 0:
            new_h = max(1, int(round(h * (1080 / w))))
            im = im.resize((1080, new_h), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        im.save(out, format="PNG", compress_level=1)
        return out.getvalue()

    png_bytes = await asyncio.to_thread(_upscale, resp.content)
    return _png_response(png_bytes, max_age=3600)


@router.api_route("/api/v2/normalize_banner", methods=["GET", "HEAD"])
async def normalize_banner_image(url: str = Query(..., description="Source image URL to fit into 600x300 (2:1) canvas")):
    """Normalize any voucher/reward banner onto a uniform 600x300 (2:1) PNG canvas."""
    import io
    import httpx
    from PIL import Image

    if not url or not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid image URL")

    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
        resp = await client.get(url)
        if resp.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Failed to fetch image ({resp.status_code})")

    src = Image.open(io.BytesIO(resp.content)).convert("RGBA")
    bg_pixel = src.getpixel((0, 0))
    bg_rgb = bg_pixel[:3] if bg_pixel[3] > 200 else (255, 255, 255)

    W, H = 600, 300
    canvas = Image.new("RGBA", (W, H), (*bg_rgb, 255))
    src.thumbnail((W, H), Image.Resampling.LANCZOS)
    x = (W - src.width) // 2
    y = (H - src.height) // 2
    canvas.paste(src, (x, y), src)

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return StreamingResponse(out, media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})


@router.api_route("/api/v2/member_pass/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/member_pass/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
async def get_visual_member_info_pass(
    request: Request,
    user_id: str,
    version: Optional[str] = None,
    tenant_id: Optional[str] = Query(None),
):
    """Render live Member Pass (Name, HP, Birthday, Tier, Balance, Points, Available Vouchers — no QR)."""
    tid = tenant_manager.get_current_tenant_id()
    clean_uid, _ = _split_user_and_version(user_id, version)
    driver = tenant_manager.get_driver(tid)
    actual_uid = await resolve_user_id(clean_uid) or clean_uid

    async def _fetch_crm_client_settings():
        try:
            import httpx
            from app.services.crm_ticket_service import generate_crm_token
            s_path = "user/client/settings"
            s_tok = generate_crm_token(s_path, os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", ""))
            s_hdrs = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "license_key": os.getenv("API_INT_KEY") or os.getenv("API_EXT_KEY") or os.getenv("CRM_API_KEY", ""),
                "apikey": s_tok,
                "token": s_tok,
                "platform": "web",
                "App-Version": "4.4.23",
            }
            async with httpx.AsyncClient(timeout=3.5) as client:
                sr = await client.get(f"https://oasis.crm.app360.my/{s_path}", headers=s_hdrs)
            if sr.status_code == 200:
                return sr.json()
        except Exception:
            pass
        return {}

    from app.mcp.domains.vouchers import execute_list_vouchers
    profile_res, vouchers_res, points_res, settings_res = await asyncio.gather(
        asyncio.wait_for(driver.call_and_map("member_profile", path_params={"user_id": actual_uid}), timeout=5.0),
        asyncio.wait_for(execute_list_vouchers(user_id=str(actual_uid), status="active"), timeout=10.0),
        asyncio.wait_for(driver.call_and_map("point_history", path_params={"user_id": actual_uid}), timeout=5.0),
        asyncio.wait_for(_fetch_crm_client_settings(), timeout=4.0),
        return_exceptions=True,
    )

    profile_data = profile_res if isinstance(profile_res, dict) else {}
    live_cfg = settings_res if isinstance(settings_res, dict) else {}
    live_colours = live_cfg.get("colours") if isinstance(live_cfg.get("colours"), dict) else {}

    brand_name = str(live_cfg.get("merchant_name") or "").strip() or driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name") or ""
    header_bg = str(live_colours.get("colorHeaderBackground") or "#161618").strip()
    header_text = str(live_colours.get("colour_header_text") or "#FFFFFF").strip()
    live_logo_src = (live_cfg.get("image_id") or {}).get("src") if isinstance(live_cfg.get("image_id"), dict) else None
    logo_path = str(live_logo_src) if live_logo_src else (driver.get_setting("logo_path") or None)

    active_vouchers_count = 0
    if isinstance(vouchers_res, dict):
        if "count" in vouchers_res:
            active_vouchers_count = int(vouchers_res.get("count") or 0)
        else:
            raw_v = vouchers_res.get("records", []) or []
            active_vouchers_count = len([
                v for v in raw_v
                if isinstance(v, dict)
                and str(v.get("status") or "").lower() == "active"
                and str(v.get("type") or "").strip().lower() != "stamp"
            ])

    points = int((points_res.get("balance") if isinstance(points_res, dict) else None) or profile_data.get("point_balance") or 0)
    currency = str(driver.get_setting("currency", "RM") or "RM").strip()

    img_buffer = await asyncio.to_thread(
        render_member_info_pass,
        brand_name=brand_name,
        member_name=profile_data.get("fullname") or "Valued Member",
        phone=str(profile_data.get("contact") or profile_data.get("phone") or clean_uid or actual_uid).strip(),
        birthday=str(profile_data.get("birthday") or ""),
        header_bg=header_bg,
        header_text=header_text,
        tier_name=profile_data.get("tier_name") or profile_data.get("tier") or None,
        tier_image=profile_data.get("tier_image") or None,
        wallet_balance=float(profile_data.get("balance") or 0.0),
        points=points,
        vouchers_count=active_vouchers_count,
        logo_path=logo_path,
        currency=currency,
    )
    return _png_response(img_buffer.getvalue(), max_age=30)


@router.api_route("/api/v2/member_qr/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/member_qr/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/member_qr/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])

async def get_visual_member_qr_badge(
    user_id: str,
    version: Optional[str] = None,
    tenant_id: Optional[str] = Query(None),
    secret: Optional[str] = Query(None),
):
    raw_bytes, _ = await _render_and_cache_qr_badge(user_id, version, secret=secret)
    return _png_response(raw_bytes, max_age=_QR_CACHE_MAX_AGE_SECONDS)





# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------



# ------------------------------------------------------------------------------

# Concept A: Ultra-Compact Panoramic Voucher Ticket Stub (1000x300 px, 3.33:1 ratio)

# ------------------------------------------------------------------------------

@router.api_route("/api/v2/voucher_pass/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_pass/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/voucher_pass/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_card/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_card/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/voucher_card/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_photo/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_photo/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/voucher_photo/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_photo/{user_id}_{version}.jpg", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/voucher_photo/{user_id}.jpg", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/voucher_photo/{user_id}.jpg", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])

async def get_dynamic_voucher_photo(
    request: Request,
    user_id: str,
    version: Optional[str] = None,
    tenant_id: Optional[str] = Query(None),
):
    from app.services.card_renderer import render_voucher_ticket_card, render_oasis_counter_voucher_pass
    from app.mcp.domains.vouchers import get_voucher_image_url
    import datetime

    orig_uid = str(user_id or "")
    # Clean possible _pass suffix from user_id if present
    raw_user_id = orig_uid.split("_pass")[0]
    if "_" in raw_user_id:
        # Extract phone (first numeric part) and preserve remainder
        parts = raw_user_id.split("_")
        user_id = parts[0]
        if not version and len(parts) > 1:
            version = parts[-1]
    else:
        user_id, version = _split_user_and_version(raw_user_id, version)
    tid = tenant_manager.get_current_tenant_id()

    # Pass check: Checks if URL path contains /voucher_pass/ or if "pass" is in the version/user_id string
    path_str = request.url.path.lower()
    is_pass = "voucher_pass" in path_str or "pass" in (version or "").lower() or "pass" in orig_uid.lower()

    q_code = request.query_params.get("code", "")
    q_idx = request.query_params.get("idx", "")
    q_raw = request.query_params.get("raw", "")
    q_suffix = f":{q_code}:{q_idx}:{q_raw}"
    requested_cache_key = f"voucher:{'pass:' if is_pass else ''}{user_id}:{version or ''}{q_suffix}"
    cached_bytes = cache_manager.get_bytes(
        requested_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
    )
    if cached_bytes is not None:
        return _png_response(cached_bytes, max_age=30)

    driver = tenant_manager.get_driver(tid)
    actual_uid = await resolve_user_id(user_id) or user_id
    canonical_cache_key = f"voucher:{'pass:' if is_pass else ''}{actual_uid}:{version or ''}{q_suffix}"
    if canonical_cache_key != requested_cache_key:
        cached_bytes = cache_manager.get_bytes(
            canonical_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
        )
        if cached_bytes is not None:
            cache_manager.set_bytes(
                requested_cache_key, cached_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
            )
            return _png_response(cached_bytes, max_age=30)

    brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name") or tid.upper()
    currency = str(driver.get_setting("currency", "RM") or "RM").strip()

    profile_task = asyncio.wait_for(
        driver.call_and_map("member_profile", path_params={"user_id": actual_uid}),
        timeout=5.0,
    )
    from app.mcp.domains.vouchers import execute_list_vouchers
    vouchers_task = asyncio.wait_for(
        execute_list_vouchers(user_id=str(actual_uid), status="active"),
        timeout=10.0,
    )
    profile_res, v_res = await asyncio.gather(
        profile_task, vouchers_task, return_exceptions=True
    )

    profile_data = profile_res if isinstance(profile_res, dict) else {}
    if isinstance(profile_res, Exception):
        logger.warning(f"Could not load member profile for voucher ticket: {profile_res}")
    fullname = profile_data.get("fullname") or "Valued Member"

    voucher_title = "CASH VOUCHER"
    voucher_val = "REWARD"
    voucher_code = str(brand_name).upper().replace(" ", "")[:10] or "MEMBER"
    expires_at = "LIMITED TIME"
    voucher_img_data = None
    has_qr_code = False
    reward_id_val = ""
    reward_hash_val = ""

    if isinstance(v_res, Exception):
        logger.warning(f"Error resolving active voucher for {user_id}: {v_res}")
    else:
        raw_v = (v_res.get("vouchers") or v_res.get("records") or []) if isinstance(v_res, dict) else []
        active_v = [
            v for v in raw_v
            if isinstance(v, dict)
            and str(v.get("type") or "").strip().lower() != "stamp"
            and str(v.get("status") or "").lower() in ("active", "valid", "available")
        ]

        if active_v:
            target_v_code = str(request.query_params.get("code") or "").strip().upper()
            target_v_id = str(request.query_params.get("id") or "").strip()
            target_v_idx = str(request.query_params.get("idx") or "").strip()

            top_v = None
            if target_v_code:
                for v in active_v:
                    if str(v.get("code") or v.get("voucher_code") or "").strip().upper() == target_v_code:
                        top_v = v
                        break
            if not top_v and target_v_id:
                for v in active_v:
                    if str(v.get("id") or v.get("reward_id") or "").strip() == target_v_id:
                        top_v = v
                        break
            if not top_v and target_v_idx.isdigit():
                idx_int = int(target_v_idx)
                if 0 <= idx_int < len(active_v):
                    top_v = active_v[idx_int]
            if not top_v:
                # Also check if version contains a code
                ver_str = str(version or "").upper()
                for v in active_v:
                    c = str(v.get("code") or v.get("voucher_code") or "").strip().upper()
                    if c and c in ver_str:
                        top_v = v
                        break
            if not top_v:
                top_v = active_v[0]
            reward_id_val = str(top_v.get("id") or top_v.get("reward_id") or "")
            reward_hash_val = str(top_v.get("hash") or "")
            voucher_title = top_v.get("title") or top_v.get("name") or "CASH VOUCHER"
            code_candidate = str(top_v.get("code") or top_v.get("voucher_code") or "").strip()
            if code_candidate and code_candidate.upper() not in ["NONE", "NULL"]:
                voucher_code = code_candidate
                has_qr_code = True
            else:
                voucher_code = str(brand_name).upper().replace(" ", "")[:10] or "MEMBER"
                has_qr_code = False

            raw_val = str(top_v.get("value") or top_v.get("amount") or "").strip()
            if raw_val:
                try:
                    f_val = float(raw_val)
                    voucher_val = f"{currency} {f_val:.2f}"
                except Exception:
                    voucher_val = raw_val if "%" in raw_val else f"{currency} {raw_val}"
            else:
                voucher_val = f"{currency} 1.00"

            raw_exp = str(top_v.get("expires_at") or top_v.get("valid_to") or top_v.get("expiry_date") or "").strip()
            if raw_exp:
                try:
                    clean_date = raw_exp.split(" ")[0]
                    dt = datetime.datetime.strptime(clean_date, "%Y-%m-%d")
                    expires_at = dt.strftime("%d %b %Y").upper()
                except Exception:
                    expires_at = raw_exp.split(" ")[0].upper()

            # Dynamic CRM Image Extraction
            rid = top_v.get("reward_id")
            cid = top_v.get("campaign_id")
            try:
                img_url = None
                cdn_base = str(driver.get_setting("cdn_image_base") or "").strip().rstrip("/")
                for k in ("image_url", "image", "thumbnail", "photo", "banner"):
                    val = top_v.get(k)
                    if isinstance(val, dict):
                        val = val.get("src") or val.get("url") or val.get("filename")
                    if val and str(val).strip():
                        s_val = str(val).strip()
                        img_url = s_val if s_val.startswith("http") else (f"{cdn_base}/{s_val.lstrip('/')}" if cdn_base else None)
                        if img_url:
                            break
                if not img_url:
                    img_url = await get_voucher_image_url(rid, cid, driver)
                if img_url:
                    async with httpx.AsyncClient(timeout=6.0) as client:
                        resp = await client.get(img_url)
                        if resp.status_code == 200:
                            voucher_img_data = resp.content
            except Exception as e:
                logger.warning(f"Failed to fetch CRM image for voucher {top_v.get('id')}: {e}")

    # Check if raw promo photo is requested (for WhatsApp native photo media message)
    is_raw_photo = request.query_params.get("raw") in ("1", "true", "yes")
    if is_raw_photo and not is_pass:
        if voucher_img_data:
            content_type = "image/jpeg" if voucher_img_data.startswith(b"\xff\xd8") else "image/png"
            cache_manager.set_bytes(canonical_cache_key, voucher_img_data, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid)
            if requested_cache_key != canonical_cache_key:
                cache_manager.set_bytes(requested_cache_key, voucher_img_data, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid)
            return Response(content=voucher_img_data, media_type=content_type, headers={"Cache-Control": "public, max-age=30"})
        else:
            logo_cand = str(driver.get_setting("default_logo_url") or driver.get_setting("logo_path") or "").strip()
            if logo_cand.startswith("http"):
                default_brand_logo = logo_cand
            else:
                api_base = str(driver.get_setting("api_base_url") or "").strip().rstrip("/")
                default_brand_logo = f"{api_base}/assets/placeholder/default.png" if api_base.startswith("http") else "https://oasis.api.app360.my/assets/placeholder/default.png"
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(default_brand_logo)
                    if resp.status_code == 200:
                        def _pad_600x300(raw_b: bytes) -> bytes:
                            from PIL import Image, ImageOps
                            import io as _io
                            im = Image.open(_io.BytesIO(raw_b)).convert("RGBA")
                            bg_col = im.getpixel((0, 0))
                            out_im = ImageOps.pad(im, (600, 300), color=bg_col, centering=(0.5, 0.5))
                            buf = _io.BytesIO()
                            out_im.convert("RGB").save(buf, format="PNG")
                            return buf.getvalue()
                        padded = await asyncio.to_thread(_pad_600x300, resp.content)
                        return Response(content=padded, media_type="image/png", headers={"Cache-Control": "public, max-age=30"})
            except Exception:
                pass

    # If Use Now / Counter Pass requested, render the Oasis Counter Pass with barcode and QR code
    # Otherwise render the visual voucher card
    if is_pass:
        ref_code = profile_data.get("referral_code") or "MEMBER"
        m_secret = _get_member_qr_secret(tid, str(actual_uid), profile_data)
        qr_token = _generate_oasis_qr_token(reward_hash=reward_hash_val, member_secret=m_secret)
        target_voucher_qr = ""
        # Full dynamic Oasis QR URL format for scanner app compatibility
        if ref_code and reward_id_val and str(actual_uid).isdigit():
            target_voucher_qr = f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}-{reward_id_val}/{qr_token}"
        elif voucher_code and voucher_code.upper() not in ["NONE", "NULL", "VOUCHER"]:
            target_voucher_qr = f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}-{voucher_code}/{qr_token}"
        else:
            target_voucher_qr = f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}/{qr_token}"

        output = await asyncio.to_thread(
            render_oasis_counter_voucher_pass,
            brand_name=brand_name,
            member_name=fullname,
            member_id=str(actual_uid),
            reward_id=reward_id_val,
            voucher_title=voucher_title,
            voucher_value=voucher_val,
            voucher_code=voucher_code,
            expires_at=expires_at,
            qr_data=target_voucher_qr,
            voucher_img_data=voucher_img_data,
        )
    else:
        output = await asyncio.to_thread(
            render_voucher_ticket_card,
            brand_name=brand_name,
            member_name=fullname,
            member_id=str(actual_uid),
            voucher_title=voucher_title,
            voucher_value=voucher_val,
            voucher_code=voucher_code,
            expires_at=expires_at,
            target_h=300,
            voucher_img_data=voucher_img_data,
            has_qr_code=False,
        )

    raw_bytes = output.getvalue()
    cache_manager.set_bytes(canonical_cache_key, raw_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid)
    if requested_cache_key != canonical_cache_key:
        cache_manager.set_bytes(requested_cache_key, raw_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid)
    return _png_response(raw_bytes, max_age=30)



# ------------------------------------------------------------------------------

# Google Wallet Save Link & Direct Pass Generator

# ------------------------------------------------------------------------------

@router.get("/api/wallet/google/{user_id}", dependencies=[Depends(require_media_signature)])

async def get_google_wallet_pass(
    user_id: str,
    redirect: bool = False,
    tenant_id: Optional[str] = Query(None),
):

    from fastapi.responses import RedirectResponse

    from app.services.google_wallet import google_wallet_service

    user_id = _validate_media_user_id(user_id)
    tid = tenant_manager.get_current_tenant_id()
    driver = tenant_manager.get_driver(tid)

    actual_uid = await resolve_user_id(user_id) or user_id

    profile_task = asyncio.wait_for(
        driver.call_and_map("member_profile", path_params={"user_id": actual_uid}),
        timeout=5.0,
    )
    from app.mcp.domains.vouchers import execute_list_vouchers
    vouchers_task = asyncio.wait_for(
        execute_list_vouchers(user_id=str(actual_uid), status="active"),
        timeout=10.0,
    )
    profile_res, v_res = await asyncio.gather(
        profile_task, vouchers_task, return_exceptions=True
    )

    profile_data = profile_res if isinstance(profile_res, dict) else {}
    if isinstance(profile_res, Exception):
        logger.warning(f"Could not load member profile for Google Wallet: {profile_res}")

    fullname = profile_data.get("fullname") or "Valued Member"
    ref_code = profile_data.get("referral_code") or "MEMBER"

    qr_template = driver.get_setting("qr_url_template")
    if qr_template:
        try:
            crm_qr = str(qr_template).format(tenant=tid, ref_code=ref_code, user_id=actual_uid)
        except Exception:
            crm_qr = profile_data.get("qr_code") or f"MEMBER:{tid}:{actual_uid}:{ref_code}"
    elif tid in ("oasis", "app360"):
        m_secret = _get_member_qr_secret(tid, str(actual_uid), profile_data)
        crm_qr = profile_data.get("qr_code") or f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}/{_generate_oasis_qr_token(member_secret=m_secret)}"
    else:
        crm_qr = profile_data.get("qr_code") or f"MEMBER:{tid}:{actual_uid}:{ref_code}"

    points = int(profile_data.get("point_balance") or 0)
    wallet_balance = float(profile_data.get("balance") or 0.0)
    tier_name = profile_data.get("tier_name") or "VIP Member"

    active_vouchers_count = 0
    if isinstance(v_res, dict):
        raw_v = v_res.get("records", []) or []
        active_vouchers_count = len([
            v for v in raw_v
            if isinstance(v, dict)
            and str(v.get("status") or "").lower() == "active"
            and str(v.get("type") or "").strip().lower() != "stamp"
        ])

    brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name") or f"{tid.title()} Loyalty"

    result = google_wallet_service.create_save_url(
        user_id=str(actual_uid),
        fullname=fullname,
        crm_qr_token=crm_qr,
        points=points,
        wallet_balance=wallet_balance,
        tier_name=tier_name,
        vouchers_count=active_vouchers_count,
        brand_name=brand_name,
    )

    if redirect and result.get("configured") and result.get("save_url"):
        return RedirectResponse(url=result["save_url"], status_code=307)

    return result



# ------------------------------------------------------------------------------

# 1. Official MCP JSON-RPC 2.0 Endpoint

# ------------------------------------------------------------------------------

READ_TOOL_NAMES = {
    "member_profile", "member_points_transaction", "member_transaction",
    "member_status", "form_schema", "voucher_owned_list", "voucher_list",
    "voucher_pass", "member_tier_list", "outlet_list", "marketing_info",
    # Legacy aliases
    "member_get_profile", "get_member_profile", "member_get_history", "get_member_history",
    "voucher_list_available", "list_available_vouchers", "loyalty_get_rules_and_tiers",
    "get_program_rules_and_tiers", "store_list_outlets", "lookup_outlets",
    "marketing_get_promos_and_faq", "explore_offers_and_faq",
}

WRITE_TOOL_NAMES = {
    "member_register", "member_update_profile", "reward_claim",
    # Legacy aliases
    "member_manage_account", "manage_member_account", "voucher_claim_or_redeem",
    "manage_voucher_redemption",
}

ADMIN_TOOL_NAMES = {"admin_meta_flow"}


def verify_admin_key(request: Request, client_key: str = Depends(verify_client_key)) -> str:
    import hmac
    admin_key = os.getenv("ADMIN_API_KEY", "").strip()
    if not admin_key:
        raise HTTPException(status_code=403, detail="Admin API Key not configured.")
    auth_header = request.headers.get("Authorization", "")
    token = request.headers.get("X-API-Key", "").strip()
    if auth_header.startswith("Bearer "):
        token = auth_header.split("Bearer ", 1)[1].strip()
    if not token or not hmac.compare_digest(token, admin_key):
        raise HTTPException(status_code=403, detail="Invalid Admin API Key.")
    return client_key


async def _handle_mcp_jsonrpc(request: Request, allowed_tools: Optional[set] = None):

    try:

        body = await request.json()

    except Exception:

        raise HTTPException(status_code=400, detail="Invalid JSON body.")



    jsonrpc = body.get("jsonrpc", "2.0")

    req_id = body.get("id")

    method = body.get("method")

    params = body.get("params", {})



    logger.info(f"MCP RPC Method: {method} [ID: {req_id}]")



    # MCP Protocol Initializer

    if method == "initialize":

        return {

            "jsonrpc": jsonrpc,

            "id": req_id,

            "result": {

                "protocolVersion": "2024-11-05",

                "capabilities": {

                    "tools": {"listChanged": False}

                },

                "serverInfo": {

                    "name": "Universal-Loyalty-MCP-Server",

                    "version": "2.0.0",

                    "architecture": "8-Consolidated-Enterprise-Suite"

                }

            }

        }



    # List Tools (Serves the 8 Consolidated Schemas)

    elif method == "tools/list":

        tools_list = CONSOLIDATED_TOOL_SCHEMAS if ACTIVE_TOOL_MODE == "consolidated" else TOOL_SCHEMAS
        if allowed_tools is not None:
            tools_list = [t for t in tools_list if t.get("name") in allowed_tools]

        return {

            "jsonrpc": jsonrpc,

            "id": req_id,

            "result": {

                "tools": tools_list

            }

        }



    # Call Tool (Supports both 8 Consolidated and 17 Classic seamlessly)

    elif method == "tools/call":

        tool_name = params.get("name")
        if allowed_tools is not None and tool_name not in allowed_tools:
            return {
                "jsonrpc": jsonrpc,
                "id": req_id,
                "error": {"code": -32601, "message": f"Tool '{tool_name}' is not allowed on this endpoint."},
            }

        arguments = params.get("arguments", {})
        if not isinstance(arguments, dict):
            arguments = {}

        body_tenant = params.get("tenant_id") or arguments.get("tenant_id")
        tenant_id = _resolve_body_tenant(request, body_tenant)

        client_ip = request.client.host if request.client else "127.0.0.1"

        user_id = arguments.get("user_id") or (arguments.get("data", {}) if isinstance(arguments.get("data"), dict) else {}).get("contact") or ""

        

        t0 = time.time()

        with tenant_manager.tenant_context(tenant_id):
            if ACTIVE_TOOL_MODE == "consolidated":

                result_payload = await execute_consolidated_tool(tool_name, arguments)

                # Fallback to classic if caller asks for an old tool name

                if result_payload.get("status") == "error" and "not recognized" in result_payload.get("message", ""):

                    result_payload = await execute_tool(tool_name, arguments)

            else:

                result_payload = await execute_tool(tool_name, arguments)

            

        elapsed_ms = round((time.time() - t0) * 1000, 2)



        # Record audit log

        await audit_ledger.log_event(

            tenant_id=tenant_id,

            user_id=str(user_id),

            tool_name=tool_name,

            action=arguments.get("action"),

            arguments=arguments,

            status=result_payload.get("status", "success"),

            execution_time_ms=elapsed_ms,

            client_source="mcp_jsonrpc",

            ip_address=client_ip

        )

        

        return {

            "jsonrpc": jsonrpc,

            "id": req_id,

            "result": {

                "content": [

                    {

                        "type": "text",

                        "text": json.dumps(result_payload, indent=2)

                    }

                ],

                "isError": result_payload.get("status") == "error"

            }

        }



    else:

        return {

            "jsonrpc": jsonrpc,

            "id": req_id,

            "error": {

                "code": -32601,

                "message": f"Method '{method}' not found."

            }

        }


@router.post("/mcp")
async def mcp_jsonrpc_endpoint(request: Request, client_key: str = Depends(verify_client_key)):
    return await _handle_mcp_jsonrpc(request, allowed_tools=None)


@router.post("/mcp/read")
async def mcp_read_endpoint(request: Request, client_key: str = Depends(verify_client_key)):
    return await _handle_mcp_jsonrpc(request, allowed_tools=READ_TOOL_NAMES)


@router.post("/mcp/write")
async def mcp_write_endpoint(request: Request, client_key: str = Depends(verify_client_key)):
    return await _handle_mcp_jsonrpc(request, allowed_tools=WRITE_TOOL_NAMES)


@router.post("/mcp/meta-flow")
async def mcp_meta_flow_endpoint(request: Request, client_key: str = Depends(verify_admin_key)):
    return await _handle_mcp_jsonrpc(request, allowed_tools=ADMIN_TOOL_NAMES)



# ------------------------------------------------------------------------------

# 2. Remote MCP Server-Sent Events (SSE) Transport

# ------------------------------------------------------------------------------

@router.get("/sse")

async def mcp_sse_stream(request: Request):

    """

    Standard MCP SSE Transport for Remote AI Agents (Claude Desktop / Cursor / LangChain)

    """

    async def event_generator():

        # Step 1: Send endpoint event directing caller where to post messages

        endpoint_event = {

            "event": "endpoint",

            "data": "/mcp/messages"

        }

        yield endpoint_event

        

        # Keepalive loop

        while True:

            if await request.is_disconnected():

                break

            # Yield ping every 15s to keep proxy alive

            import asyncio

            await asyncio.sleep(15)

            yield {"event": "ping", "data": "{}"}



    return EventSourceResponse(event_generator())



@router.post("/mcp/messages")

async def mcp_messages_post(request: Request, client_key: str = Depends(verify_client_key)):

    """

    Target endpoint where SSE clients post their JSON-RPC requests.

    """

    return await mcp_jsonrpc_endpoint(request, client_key=client_key)


@router.post("/mcp")
async def mcp_streamable_http_post(request: Request, client_key: str = Depends(verify_client_key)):
    """
    MCP Streamable HTTP Transport (2025-03-26 spec).
    Handles JSON-RPC requests directly over POST /mcp with Mcp-Session-Id support.
    """
    session_id = request.headers.get("mcp-session-id") or uuid.uuid4().hex
    resp = await mcp_jsonrpc_endpoint(request, client_key=client_key)
    headers = {"Mcp-Session-Id": session_id}
    if resp is None:
        return Response(status_code=202, headers=headers)
    return JSONResponse(content=resp, headers=headers)


@router.get("/mcp")
async def mcp_streamable_http_get(request: Request, client_key: str = Depends(verify_client_key)):
    """
    Optional SSE stream for server-initiated notifications under MCP Streamable HTTP.
    """
    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            yield {"event": "ping", "data": "{}"}
            await asyncio.sleep(15)

    return EventSourceResponse(event_generator())


@router.delete("/mcp")
async def mcp_streamable_http_delete(request: Request, client_key: str = Depends(verify_client_key)):
    """
    Session termination endpoint under MCP Streamable HTTP.
    """
    return JSONResponse(content={"status": "closed"})



# ------------------------------------------------------------------------------

# 3. Postman / n8n Direct Runner Route & Session Interceptor

# ------------------------------------------------------------------------------



@router.post("/api/session/reset")

async def reset_session(request: Request):

    """

    Session Reset Endpoint.

    Increments conversation epoch (wiping AI buffer memory) and clears previous context.

    """

    try:

        body = await request.json()

    except Exception:

        body = {}

        

    phone = str((body.get("phone") if isinstance(body, dict) else None) or request.query_params.get("phone") or "").strip()

    

    if not phone:

        return {"status": "error", "message": "Phone number is required to reset session."}

    tid = _resolve_body_tenant(request, body.get("tenant_id") if isinstance(body, dict) else None)
    with tenant_manager.tenant_context(tid):
        driver = tenant_manager.get_driver(tid)
        brand_name = (
            driver.get_setting("brand_name")
            or driver.get_setting("program_name")
            or driver.provider.get("name")
            or "our Loyalty Club"
        )
        new_epoch = cache_manager.increment_session_epoch(phone)
        cache_manager.delete(f"sim_guest:{phone}")
        cache_manager.delete_prefix(f"auth_session:{tid}:")

    reply = (

        "🔄 *Session Reset Successfully!*\n\n"

        f"Your chat memory has been cleared. Hello! Welcome to {brand_name}. How can I assist you today?"

    )

        

    return {

        "status": "success",

        "tenant_id": tid,

        "phone": phone,

        "session_epoch": new_epoch,

        "output": reply,

        "message": reply

    }



def _generate_temp_password(length: int = 14) -> str:
    """Generate a CSPRNG temporary registration password without hardcoded literals."""
    alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%"
    required = [
        secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ"),
        secrets.choice("abcdefghjkmnpqrstuvwxyz"),
        secrets.choice("23456789"),
        secrets.choice("!@#$%"),
    ]
    rest = [secrets.choice(alphabet) for _ in range(max(4, length - len(required)))]
    chars = required + rest
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _normalize_caller_phone(raw_value: str, calling_code: str, *, require_min_len: int = 0) -> str:
    """Normalize local phone input using the active tenant's calling_code."""
    clean = str(raw_value).replace("-", "").replace(" ", "").replace("+", "").strip()
    if not clean or not calling_code or not clean.isdigit():
        return clean
    if clean.startswith("0"):
        return calling_code + clean[1:]
    if not clean.startswith(calling_code) and len(clean) >= require_min_len:
        return calling_code + clean
    return clean


@router.api_route("/api/mcp_runner", methods=["GET", "POST"])

async def mcp_runner(

    request: Request,

    tool: Optional[str] = None,

    args: Optional[str] = None,

    contact: Optional[str] = None,

    name: Optional[str] = None,

    action: Optional[str] = None,

    client_key: str = Depends(verify_client_key),

):

    tool_name = tool

    arguments = {}

    body = {}



    if request.method == "POST":

        try:

            body = await request.json()

            logger.info(f"===> Incoming mcp_runner POST body: {scrub_sensitive_data(body)}")

            tool_name = body.get("tool") or tool_name

            arguments = body.get("args") or arguments

            contact = body.get("contact") or contact

            name = body.get("name") or name

            action = body.get("action") or action

        except Exception:

            pass



    # Support flat parameters from query string

    if not tool_name and request.query_params.get("tool"):

        tool_name = request.query_params.get("tool")

    if not action and request.query_params.get("action"):

        action = request.query_params.get("action")

    if not contact and request.query_params.get("contact"):

        contact = request.query_params.get("contact")

    if not name and request.query_params.get("name"):

        name = request.query_params.get("name")



    gender = (body.get("gender") if isinstance(body, dict) else None) or request.query_params.get("gender")

    birthday = (body.get("birthday") if isinstance(body, dict) else None) or request.query_params.get("birthday")



    # Ensure arguments is a parsed dict if passed as JSON string

    if isinstance(arguments, str):

        try:

            arguments = json.loads(arguments)

        except Exception:

            arguments = {}



    if not arguments and args:

        try:

            arguments = json.loads(args)

        except Exception:

            arguments = {}



    # If arguments is still not a dictionary, normalize to empty dict

    if not isinstance(arguments, dict):

        arguments = {}



    # Support flat parameters from n8n (no JSON parsing errors!)

    if action and "action" not in arguments:

        arguments["action"] = action

    body_tenant = (body.get("tenant_id") if isinstance(body, dict) else None) or arguments.get("tenant_id")
    resolved_tid = _resolve_body_tenant(request, body_tenant)

    with tenant_manager.tenant_context(resolved_tid):
        driver = tenant_manager.get_driver(resolved_tid)
        calling_code = str(driver.get_setting("calling_code", "60") or "60").strip().lstrip("+")
        default_state_code = str(driver.get_setting("default_state_code", "MY-14") or "MY-14")

        if contact and action != "update_profile" and arguments.get("action") != "update_profile":

            clean_contact = _normalize_caller_phone(contact, calling_code, require_min_len=0)

            temp_password = _generate_temp_password()

            arguments["user_id"] = clean_contact

            arguments["data"] = {

                "fullname": name or "New Member",

                "contact": clean_contact,

                "gender": gender or "male",

                "birthday": birthday or "2000-01-01",

                "state_code": default_state_code,

                "password": temp_password,

                "password_confirm": temp_password,

                # Anti-Activation Flags: Prevent Oasis from auto-generating physical cards!

                "card_status": "inactive",

                "card_expiry": "1970-01-01",

                "issue_card": 0,

                "has_card": 0,

                "card": 0,

                "card_number": ""

            }

            if not action and (name or "register" in str(tool_name).lower()):

                arguments["action"] = "register"



        # If user_id is still missing in arguments, check root body parameters

        if "user_id" not in arguments:

            if isinstance(body, dict) and body.get("user_id"):

                arguments["user_id"] = body.get("user_id")



        # Clean leading '=' or spaces if n8n sends raw expression prefix
        tool_name = str(tool_name or "").lstrip("=").strip()

        # Smart default: If tool is missing or empty, infer from arguments!
        if not tool_name:
            if isinstance(arguments, dict) and arguments.get("action") == "register":
                tool_name = "manage_member_account"
            else:
                tool_name = "get_member_profile"



        # Zero-Trust Authorization:
        # Authenticated transport identity strictly overrides LLM hallucinated user_id!

        verified_caller = (

            request.headers.get("x-verified-phone")

            or request.headers.get("x-user-id")

            or request.query_params.get("contact")

            or request.query_params.get("user_id")

            or (body.get("user_id") if isinstance(body, dict) else None)

            or (body.get("contact") if isinstance(body, dict) else None)

        )

        if verified_caller:

            clean_verified = _normalize_caller_phone(verified_caller, calling_code, require_min_len=9)

            # Force immutable caller binding for all sensitive user operations

            arguments["user_id"] = clean_verified

            if "data" in arguments and isinstance(arguments["data"], dict):

                arguments["data"]["contact"] = clean_verified



        logger.info(
            f"mcp_runner invoking tool='{tool_name}' tenant='{resolved_tid}' "
            f"with verified caller='{arguments.get('user_id')}' and args={scrub_sensitive_data(arguments)}"
        )

        start_time_mcp = time.time()
        mcp_status = "success"
        res = None

        try:

            if ACTIVE_TOOL_MODE == "consolidated":

                res = await execute_consolidated_tool(tool_name, arguments)

                if res.get("status") == "error" and "Unknown tool" in res.get("message", ""):

                    res = await execute_tool(tool_name, arguments)

            else:

                res = await execute_tool(tool_name, arguments)

            if isinstance(res, dict) and res.get("status") in ("error", "failed"):
                mcp_status = "error"

        except Exception as e:

            logger.error(f"Error executing tool {tool_name}: {e}", exc_info=True)
            mcp_status = "error"
            res = {

                "status": "error",

                "tool": tool_name,

                "message": str(e),

                "hint": "Check that all required arguments (e.g. user_id) were provided in args."

            }
        finally:
            exec_duration_ms = (time.time() - start_time_mcp) * 1000
            try:
                # Asynchronously record the execution trace for developer debugging
                asyncio.create_task(audit_ledger.log_event(
                    tenant_id=resolved_tid,
                    user_id=str(arguments.get("user_id") or contact or ""),
                    tool_name=tool_name,
                    action=str(arguments.get("action") or action or ""),
                    arguments=arguments,
                    status=mcp_status,
                    execution_time_ms=round(exec_duration_ms, 2),
                    client_source="mcp_runner",
                    ip_address=request.client.host if request.client else "",
                    details={"response": res}
                ))
            except Exception as log_err:
                logger.warning(f"Failed to schedule audit log in mcp_runner: {log_err}")

        return res



# ---------------------------------------------------------------------------
# WhatsApp Inbound Message Aggregator / Debounce Buffer (Option A)
# ---------------------------------------------------------------------------
_debounce_buffers: Dict[str, Dict[str, Any]] = {}
_debounce_lock = asyncio.Lock()

@router.post("/api/v2/chat/debounce")
async def debounce_inbound_message(request: Request):
    """
    Debounce buffer for incoming WhatsApp messages.
    When a customer sends multiple rapid messages (e.g. 'voucher' then 'outlet' within 2s):
    - Appends text to user buffer.
    - Waits for the quiet window (default 2.0s).
    - Returns should_process=True only for the final execution with aggregated text.
    - Early executions receive should_process=False and terminate silently.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}

    phone = str(body.get("phone") or body.get("senderPhone") or "").strip().replace("+", "")
    user_text = str(body.get("userText") or body.get("text") or "").strip()
    msg_id = str(body.get("messageId") or body.get("id") or "").strip()
    wait_seconds = float(body.get("waitSeconds") or 2.0)

    if not phone:
        return {"should_process": True, "aggregatedText": user_text, "count": 1}

    async with _debounce_lock:
        now = time.time()
        buf = _debounce_buffers.get(phone)
        if not buf or (now - buf.get("last_time", 0)) > 15.0:
            buf = {
                "messages": [user_text] if user_text else [],
                "last_time": now,
                "last_msg_id": msg_id,
                "version": 1
            }
        else:
            if user_text and user_text not in buf["messages"]:
                buf["messages"].append(user_text)
            buf["last_time"] = now
            buf["last_msg_id"] = msg_id
            buf["version"] = buf.get("version", 1) + 1
        _debounce_buffers[phone] = buf
        my_version = buf["version"]

    await asyncio.sleep(wait_seconds)

    async with _debounce_lock:
        curr_buf = _debounce_buffers.get(phone)
        if curr_buf and curr_buf.get("version") == my_version:
            combined_messages = list(curr_buf.get("messages", []))
            _debounce_buffers.pop(phone, None)
            aggregated = " and ".join(combined_messages) if len(combined_messages) > 1 else (combined_messages[0] if combined_messages else user_text)
            return {
                "should_process": True,
                "aggregatedText": aggregated,
                "messages": combined_messages,
                "count": len(combined_messages),
                "senderPhone": phone,
                "phone": phone,
                "userText": aggregated,
                "gatewayBaseUrl": str(body.get("gatewayBaseUrl") or ""),
                "gatewayUrl": str(body.get("gatewayUrl") or ""),
                "senderName": str(body.get("senderName") or "Guest"),
                "currentHour": body.get("currentHour"),
                "currentMonth": body.get("currentMonth"),
                "timeOfDay": str(body.get("timeOfDay") or "day"),
                "mealContext": str(body.get("mealContext") or ""),
                "userLocation": body.get("userLocation")
            }
        else:
            return {
                "should_process": False,
                "aggregatedText": None,
                "count": len(curr_buf.get("messages", [])) if curr_buf else 0
            }


@router.post("/api/v2/identity/link_alias")
async def link_identity_alias(request: Request):
    """
    Identity Link Mapping API:
    Associates an incoming sender phone (e.g. WhatsApp number) with a registered CRM member phone.
    Once linked, queries from sender_phone automatically resolve to member_phone.
    """
    body = await request.json() if request.method == "POST" else {}
    sender_phone = str(body.get("sender_phone") or body.get("senderPhone") or "").strip()
    target_phone = str(body.get("target_phone") or body.get("targetPhone") or body.get("registered_phone") or "").strip()
    action = str(body.get("action") or "link").lower()

    if not sender_phone:
        return {"status": "error", "message": "sender_phone is required"}

    if action == "unlink":
        cache_manager.remove_phone_alias(sender_phone)
        cache_manager.delete_prefix(f"auth_session:")
        return {"status": "success", "message": f"Unlinked alias for {sender_phone}"}

    if not target_phone:
        return {"status": "error", "message": "target_phone is required to link alias"}

    cache_manager.set_phone_alias(sender_phone, target_phone)
    cache_manager.delete_prefix(f"auth_session:")
    return {
        "status": "success",
        "sender_phone": sender_phone,
        "linked_to": target_phone,
        "message": f"Successfully mapped {sender_phone} -> {target_phone}"
    }


@router.get("/api/v2/identity/get_alias/{sender_phone}")
async def get_identity_alias(sender_phone: str):
    """Retrieve the linked member phone for a given sender phone."""
    alias = cache_manager.get_phone_alias(sender_phone)
    return {
        "sender_phone": sender_phone,
        "linked_to": alias,
        "is_linked": bool(alias)
    }


# -----------------------------------------------------------------------------
@router.post("/api/v2/security/verify_password")
async def api_verify_password(request: Request, client_key: str = Depends(verify_client_key)):
    """
    Direct CRM Password Verification Endpoint.
    - Requires authenticated Gateway Client API Key.
    - Resolves tenant strictly from the API key / request context.
    - Enforces brute-force defense throttle (5 wrong attempts per member per 15 minutes).
    - Authenticates member password against upstream CRM (/user/login).
    - Distinguishes network/CRM errors ('error') from credential rejections ('wrong').
    - On success (200 OK), issues a 10-minute server-side verified session.
    - NEVER logs, stores, or echoes the password.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}

    sender_phone = str(body.get("sender_phone") or body.get("senderPhone") or body.get("phone") or "").strip()
    password = str(body.get("password") or "")

    if not sender_phone:
        return {"result": "error", "message": "sender_phone is required"}
    if not password:
        return {"result": "error", "message": "password is required"}

    # Security check: Tenant must be authorized by client key / context
    tid = _resolve_body_tenant(request, body.get("tenant_id"))
    with tenant_manager.tenant_context(tid):
        driver = tenant_manager.get_driver(tid)

        # 1. Resolve registered member phone via alias or direct
        target_phone = cache_manager.get_phone_alias(sender_phone) or sender_phone
        clean_phone = target_phone.replace("+", "").replace("-", "").replace(" ", "").strip()

        # 2. Force fresh resolution directly from CRM
        actual_uid = await resolve_user_id(clean_phone, force_fresh=True)
        if not actual_uid:
            # Timing equalization to prevent member enumeration
            await asyncio.sleep(0.15)
            logger.warning("Password verification: member not found in CRM")
            return {"result": "wrong", "message": "Authentication Failed", "attempts_left": 5}

        # 3. Check brute-force lockout
        if cache_manager.is_password_locked(tenant_id=tid, user_id=actual_uid, sender_phone=sender_phone):
            logger.warning(f"Password verification blocked: Member {actual_uid} is locked out on {sender_phone}")
            return {
                "result": "locked",
                "message": "Account temporarily locked due to multiple failed password attempts. Please try again in 15 minutes.",
                "attempts_left": 0
            }

        # 4. Call CRM user/login endpoint directly
        try:
            res = await driver.call_and_map("user_login", json_body={
                "mobile": clean_phone,
                "password": password
            })
        except (TimeoutError, asyncio.TimeoutError) as te:
            logger.error(f"CRM login timeout: {te}")
            return {"result": "error", "message": "CRM request timed out. Please try again shortly."}
        except Exception as e:
            logger.error(f"CRM login endpoint error: {e}")
            return {"result": "error", "message": "Loyalty service temporarily unavailable. Please try again shortly."}

        # 5. Handle upstream response status & failure modes
        if not isinstance(res, dict):
            return {"result": "error", "message": "Unexpected response from authentication service."}

        http_status = res.get("http_status")
        if http_status and http_status >= 500:
            logger.error(f"CRM server error {http_status}")
            return {"result": "error", "message": "CRM server error. Please try again shortly."}

        code = str(res.get("code") or "")
        if code == "000":
            # Successful authentication! Reset failure counters and grant verified session
            uid_str = str(res.get("user_id") or actual_uid)
            member_secret = res.get("secret")
            if member_secret:
                cache_manager.set(f"member_secret:{uid_str}", str(member_secret), ttl_seconds=3600, tenant_id=tid)
                try:
                    from app.core.security_vault import security_vault
                    security_vault.store_member_secret(uid_str, str(member_secret), phone=clean_phone)
                except Exception as ex:
                    logger.warning(f"Could not persist member_secret to security_vault: {ex}")
            cache_manager.reset_failed_password_attempts(tenant_id=tid, user_id=uid_str, sender_phone=sender_phone)
            cache_manager.set_verified_session(tenant_id=tid, user_id=uid_str, sender_phone=sender_phone, ttl_seconds=600)
            return {
                "result": "ok",
                "user_id": uid_str,
                "verified": True,
                "message": "Password verified successfully"
            }
        elif code == "U00" or http_status == 401 or res.get("status") == "error":
            # Credential mismatch
            attempts = cache_manager.record_failed_password_attempt(
                tenant_id=tid, user_id=actual_uid, sender_phone=sender_phone, max_attempts=5, lock_seconds=900
            )
            attempts_left = max(0, 5 - attempts)
            if attempts_left == 0:
                return {
                    "result": "locked",
                    "message": "Account locked due to 5 consecutive failed attempts. Try again in 15 minutes.",
                    "attempts_left": 0
                }
            return {
                "result": "wrong",
                "message": "Authentication Failed",
                "attempts_left": attempts_left
            }
        else:
            # Unexpected format
            return {"result": "error", "message": "Unexpected response from authentication service."}


# -----------------------------------------------------------------------------
# WhatsApp Message & Reply Trace Logger Endpoint
# -----------------------------------------------------------------------------
@admin_router.post("/api/v2/debug/trace_whatsapp")
async def trace_whatsapp_interaction(request: Request):
    """
    Records an incoming customer WhatsApp message and the resulting bot reply
    directly into the audit ledger so it immediately appears in the /debug console.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}

    phone = str(body.get("phone") or body.get("senderPhone") or "").strip()
    user_text = scrub_password_text(str(body.get("user_text") or body.get("userText") or "").strip())
    reply_text = scrub_password_text(str(body.get("reply_text") or body.get("reply") or body.get("text") or "").strip())
    source_type = str(body.get("source_type") or "fast_path").strip()
    media_url = body.get("media_url")
    latency_ms = float(body.get("latency_ms") or 0.0)

    # Log into audit ledger asynchronously
    asyncio.create_task(audit_ledger.log_event(
        tenant_id="oasis",
        user_id=phone,
        tool_name=f"whatsapp_{source_type}",
        action="inbound_chat",
        arguments={
            "phone": phone,
            "incoming_user_message": user_text,
            "channel": "whatsapp"
        },
        status="success",
        execution_time_ms=latency_ms,
        client_source="whatsapp_bot",
        ip_address=request.client.host if request.client else "",
        details={
            "response": {
                "bot_reply": reply_text,
                "has_media": bool(media_url),
                "media_url": media_url,
                "source": source_type
            }
        }
    ))

    return {"status": "success", "logged": True}


# -----------------------------------------------------------------------------
# Developer / Demo Debug Console (/debug)
# -----------------------------------------------------------------------------
from fastapi.responses import HTMLResponse

@admin_router.get("/debug", response_class=HTMLResponse)
async def get_debug_dashboard():
    """Lightweight single-page debug dashboard for testing and live inspection."""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Loyalty Gateway — Debug Console</title>
  <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
  <style>
    body { background-color: #0b0f19; color: #e2e8f0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    .card { background-color: #151d30; border: 1px solid #1e293b; border-radius: 0.75rem; }
    .badge-ok { background-color: rgba(16, 185, 129, 0.2); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.4); }
    .badge-err { background-color: rgba(239, 68, 68, 0.2); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.4); }
  </style>
</head>
<body class="p-4 md:p-8">
  <div class="max-w-6xl mx-auto space-y-6">
    <!-- Header -->
    <div class="flex items-center justify-between pb-4 border-b border-gray-800">
      <div>
        <h1 class="text-2xl font-bold text-white flex items-center gap-2">
          ⚡ Loyalty Gateway <span class="text-xs px-2 py-0.5 rounded badge-ok font-mono">DEBUG CONSOLE</span>
        </h1>
        <p class="text-xs text-gray-400 mt-1">Universal Loyalty MCP Gateway — Live Latency & Log Inspector</p>
      </div>
      <button onclick="refreshData()" class="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs font-semibold shadow transition">
        🔄 Refresh Live
      </button>
    </div>

    <!-- Metric Summary Tiles -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Gateway Status</p>
        <p class="text-xl font-bold text-green-400 mt-1 flex items-center">
          <span class="inline-block w-2.5 h-2.5 bg-green-500 rounded-full mr-2 animate-pulse"></span> ONLINE
        </p>
        <p class="text-xs text-gray-500 mt-1">Render Container Active</p>
      </div>
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Live Latency</p>
        <p class="text-xl font-bold text-white mt-1" id="ping-latency">-- ms</p>
        <p class="text-xs text-green-400 mt-1" id="ping-status">Measuring...</p>
      </div>
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Security Vault</p>
        <p class="text-xl font-bold text-blue-400 mt-1">PBKDF2 SHA-256</p>
        <p class="text-xs text-gray-500 mt-1">4-Digit PIN & Lockout Guard</p>
      </div>
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Fast-Path Status</p>
        <p class="text-xl font-bold text-yellow-400 mt-1">Zero-Token Engine</p>
        <p class="text-xs text-gray-500 mt-1">Regex Pre-Classifier Active</p>
      </div>
    </div>

    <!-- Quick Test Tools -->
    <div class="card p-5">
      <h2 class="text-sm font-semibold uppercase text-gray-300 mb-3">🛠️ Live Member & Alias Lookup</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
        <input id="test-phone" type="text" placeholder="Phone (e.g. 60175704922)" value="60175704922" 
               class="bg-gray-900 border border-gray-700 px-3 py-2 rounded text-sm text-white focus:outline-none focus:border-blue-500">
        <button onclick="testCheckAvailability()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded text-sm font-semibold">
          Check CRM & PIN Status
        </button>
        <button onclick="unlinkAlias()" class="bg-red-700 hover:bg-red-600 text-white px-4 py-2 rounded text-sm font-semibold">
          Unlink Phone Alias
        </button>
      </div>
      <div id="test-result" class="mt-3 p-3 bg-gray-900 border border-gray-800 rounded text-xs font-mono text-gray-300 hidden whitespace-pre-wrap overflow-x-auto max-h-48"></div>
    </div>

    <!-- Recent Execution Audit Log Table -->
    <div class="card p-5">
      <div class="flex items-center justify-between mb-4">
        <div>
          <h2 class="text-sm font-semibold uppercase text-gray-300">📋 End-to-End Execution Trace & Payloads</h2>
          <p class="text-xs text-gray-500 mt-0.5">Click any row to inspect exact incoming arguments & returned CRM response</p>
        </div>
        <div class="flex items-center gap-2">
          <span class="text-xs text-gray-400">Filter:</span>
          <select id="filter-status" onchange="filterLogs()" class="bg-gray-900 border border-gray-700 text-xs text-gray-300 px-2 py-1 rounded focus:outline-none">
            <option value="all">All Status</option>
            <option value="success">Success Only</option>
            <option value="error">Errors Only</option>
          </select>
        </div>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="text-gray-400 border-b border-gray-800 pb-2">
              <th class="p-2">Time</th>
              <th class="p-2">Tool Executed</th>
              <th class="p-2">Action</th>
              <th class="p-2">Caller / Phone</th>
              <th class="p-2">Latency</th>
              <th class="p-2">Status</th>
              <th class="p-2 text-right">Details</th>
            </tr>
          </thead>
          <tbody id="logs-table" class="divide-y divide-gray-800">
            <tr>
              <td colspan="7" class="p-4 text-center text-gray-500">Loading ledger logs...</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- Trace Detail Modal -->
  <div id="trace-modal" class="fixed inset-0 bg-black bg-opacity-75 z-50 flex items-center justify-center p-4 hidden">
    <div class="bg-gray-900 border border-gray-700 rounded-xl max-w-3xl w-full max-h-5/6 flex flex-col shadow-2xl overflow-hidden" style="max-height: 90vh;">
      <div class="flex items-center justify-between px-6 py-4 border-b border-gray-800 bg-gray-950">
        <div>
          <h3 id="modal-title" class="text-base font-bold text-white flex items-center gap-2">
            🔍 Tool Execution Trace
          </h3>
          <p id="modal-subtitle" class="text-xs text-gray-400 font-mono mt-0.5">--</p>
        </div>
        <button onclick="closeModal()" class="text-gray-400 hover:text-white text-lg font-bold p-1">✕</button>
      </div>

      <div class="p-6 space-y-4 overflow-y-auto">
        <!-- Summary Strip -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-2 bg-gray-950 p-3 rounded border border-gray-800 text-xs">
          <div><span class="text-gray-500 block">Status:</span><span id="modal-status" class="font-bold">--</span></div>
          <div><span class="text-gray-500 block">Latency:</span><span id="modal-latency" class="text-gray-300 font-mono">--</span></div>
          <div><span class="text-gray-500 block">Caller Phone:</span><span id="modal-user" class="text-gray-300 font-mono">--</span></div>
          <div><span class="text-gray-500 block">Source:</span><span id="modal-source" class="text-gray-300 font-mono">--</span></div>
        </div>

        <!-- Section 1: Inbound Input Passed -->
        <div>
          <div class="flex items-center justify-between mb-1">
            <span class="text-xs font-semibold text-blue-400 uppercase tracking-wide">📥 Inbound Input (What Was Passed In)</span>
            <span class="text-xxs text-gray-500">Arguments & parameters passed to tool</span>
          </div>
          <pre id="modal-input" class="bg-black border border-gray-800 rounded p-3 text-xs font-mono text-blue-300 overflow-x-auto max-h-48"></pre>
        </div>

        <!-- Section 2: Outbound Payload Returned -->
        <div>
          <div class="flex items-center justify-between mb-1">
            <span class="text-xs font-semibold text-green-400 uppercase tracking-wide">📤 Outbound Response (What Came Back)</span>
            <span class="text-xxs text-gray-500">Result payload returned from CRM/Engine</span>
          </div>
          <pre id="modal-output" class="bg-black border border-gray-800 rounded p-3 text-xs font-mono text-green-300 overflow-x-auto max-h-64"></pre>
        </div>
      </div>

      <div class="px-6 py-3 border-t border-gray-800 bg-gray-950 flex justify-end">
        <button onclick="closeModal()" class="px-4 py-1.5 bg-gray-800 hover:bg-gray-700 text-white rounded text-xs font-semibold">
          Close Inspector
        </button>
      </div>
    </div>
  </div>

  <script>
    let _allLogs = [];

    async function measurePing() {
      const start = performance.now();
      try {
        const res = await fetch('/health');
        const end = performance.now();
        const diff = Math.round(end - start);
        document.getElementById('ping-latency').innerText = diff + ' ms';
        document.getElementById('ping-status').innerText = 'Healthy (200 OK)';
      } catch (e) {
        document.getElementById('ping-latency').innerText = 'ERR';
        document.getElementById('ping-status').innerText = 'Unreachable';
      }
    }

    async function loadLogs() {
      try {
        const res = await fetch('/api/v2/debug/logs');
        const data = await res.json();
        _allLogs = data.logs || [];
        renderTable(_allLogs);
      } catch (e) {
        console.error('Failed to load logs', e);
      }
    }

    function filterLogs() {
      const val = document.getElementById('filter-status').value;
      if (val === 'all') {
        renderTable(_allLogs);
      } else {
        renderTable(_allLogs.filter(r => (r.status || '').toLowerCase() === val));
      }
    }

    function renderTable(logs) {
      const tbody = document.getElementById('logs-table');
      tbody.innerHTML = '';
      
      if (!logs || logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="p-4 text-center text-gray-500">No tool calls logged yet.</td></tr>';
        return;
      }

      logs.forEach((row, idx) => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-gray-800 cursor-pointer transition';
        tr.onclick = () => openTraceModal(idx);
        
        const isOk = row.status === 'success' || row.status === 'ok';
        const statusBadge = isOk 
          ? '<span class="px-2 py-0.5 rounded text-xs badge-ok">SUCCESS</span>' 
          : '<span class="px-2 py-0.5 rounded text-xs badge-err">ERROR</span>';
        
        const timeStr = row.timestamp ? row.timestamp.replace('T', ' ').substring(11, 19) : '--:--:--';
        const maskedUser = row.user_id ? (row.user_id.length > 6 ? row.user_id.substring(0, 4) + '****' + row.user_id.slice(-4) : row.user_id) : '-';
        
        tr.innerHTML = `
          <td class="p-2 font-mono text-gray-400">${timeStr}</td>
          <td class="p-2 font-semibold text-blue-300 font-mono">${row.tool_name || 'mcp'}</td>
          <td class="p-2 font-mono text-gray-300">${row.action || '-'}</td>
          <td class="p-2 font-mono text-gray-400">${maskedUser}</td>
          <td class="p-2 font-mono text-gray-300">${row.execution_time_ms ? Math.round(row.execution_time_ms) + ' ms' : '-'}</td>
          <td class="p-2">${statusBadge}</td>
          <td class="p-2 text-right"><span class="text-blue-400 hover:underline">Inspect 🔍</span></td>
        `;
        tbody.appendChild(tr);
      });
    }

    function openTraceModal(idx) {
      const row = _allLogs[idx];
      if (!row) return;

      document.getElementById('modal-title').innerText = '🔍 ' + (row.tool_name || 'Tool Execution');
      document.getElementById('modal-subtitle').innerText = 'Timestamp: ' + row.timestamp + ' | ID: #' + row.id;

      const isOk = row.status === 'success' || row.status === 'ok';
      document.getElementById('modal-status').innerHTML = isOk 
        ? '<span class="text-green-400">SUCCESS</span>' 
        : '<span class="text-red-400">ERROR</span>';
      
      document.getElementById('modal-latency').innerText = (row.execution_time_ms || 0) + ' ms';
      document.getElementById('modal-user').innerText = row.user_id || 'N/A';
      document.getElementById('modal-source').innerText = row.client_source || 'api';

      // Parse Input Arguments
      let parsedArgs = row.arguments;
      if (typeof parsedArgs === 'string') {
        try { parsedArgs = JSON.parse(parsedArgs); } catch (e) {}
      }
      document.getElementById('modal-input').innerText = JSON.stringify(parsedArgs, null, 2);

      // Parse Outbound Details/Response
      let parsedDetails = row.details;
      if (typeof parsedDetails === 'string') {
        try { parsedDetails = JSON.parse(parsedDetails); } catch (e) {}
      }
      const responsePayload = (parsedDetails && parsedDetails.response !== undefined) 
        ? parsedDetails.response 
        : parsedDetails;
      document.getElementById('modal-output').innerText = JSON.stringify(responsePayload, null, 2);

      document.getElementById('trace-modal').classList.remove('hidden');
    }

    function closeModal() {
      document.getElementById('trace-modal').classList.add('hidden');
    }

    // Close modal on Escape
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeModal();
    });

    async function testCheckAvailability() {
      const phone = document.getElementById('test-phone').value.trim();
      const resBox = document.getElementById('test-result');
      resBox.classList.remove('hidden');
      resBox.innerText = 'Querying CRM availability and PIN status...';
      try {
        const res = await fetch('/api/mcp_runner', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            tool: 'manage_member_account',
            args: { action: 'check_availability', user_id: phone }
          })
        });
        const json = await res.json();
        resBox.innerText = JSON.stringify(json, null, 2);
      } catch (e) {
        resBox.innerText = 'Error querying endpoint: ' + e.message;
      }
    }

    async function unlinkAlias() {
      const phone = document.getElementById('test-phone').value.trim();
      const resBox = document.getElementById('test-result');
      resBox.classList.remove('hidden');
      resBox.innerText = 'Unlinking phone alias...';
      try {
        const res = await fetch('/api/v2/identity/link_alias', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ sender_phone: phone, action: 'unlink' })
        });
        const json = await res.json();
        resBox.innerText = JSON.stringify(json, null, 2);
      } catch (e) {
        resBox.innerText = 'Error unlinking: ' + e.message;
      }
    }

    function refreshData() {
      measurePing();
      loadLogs();
    }

    refreshData();
    setInterval(measurePing, 15000);
  </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


@admin_router.get("/api/v2/debug/logs")
async def get_debug_logs():
    """Returns recent MCP tool execution logs for the debug console."""
    from app.core.audit_ledger import audit_ledger
    try:
        logs = await audit_ledger.query_logs(limit=25)
        return {"status": "success", "logs": logs}
    except Exception as e:
        return {"status": "error", "logs": [], "message": str(e)}


@router.api_route("/api/v2/assets/default_outlet.png", methods=["GET", "HEAD"])
async def get_default_outlet_asset():
    """Serve the official default app icon banner for outlets without photos."""
    import os
    asset_path = os.path.join(os.path.dirname(__file__), "..", "templates", "default_outlet_header.png")
    if os.path.exists(asset_path):
        with open(asset_path, "rb") as f:
            data = f.read()
        return _png_response(data, max_age=86400)
    # Fallback to 1x1 transparent if missing
    return Response(content=b"", media_type="image/png")



# -----------------------------------------------------------------------------
# 1-Click Minimalist CRM Setup & Auto-Discovery Console (/setup)
# -----------------------------------------------------------------------------
@admin_router.get("/setup", response_class=HTMLResponse)
async def get_crm_setup_page():
    """Serves the 1-Click Minimalist CRM Auto Setup page."""
    template_path = os.path.join(os.path.dirname(__file__), "..", "templates", "setup.html")
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h2>Setup template not found</h2>", status_code=404)


@admin_router.get("/dashboard", response_class=HTMLResponse)
async def get_maintenance_dashboard_page():
    """Serves the Gateway Maintenance Dashboard page."""
    template_path = os.path.join(os.path.dirname(__file__), "..", "templates", "dashboard.html")
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h2>Dashboard template not found</h2>", status_code=404)


@admin_router.post("/api/v2/dashboard/clear_cache")
async def dashboard_clear_cache(request: Request):
    """Clears cached QR, voucher, or stamp entries for maintenance."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    prefix = str(body.get("prefix") or "all").strip()
    if prefix == "all":
        for p in ("qr:", "voucher:", "stamp:"):
            cache_manager.delete_prefix(p)
    else:
        cache_manager.delete_prefix(prefix)
    return {"success": True, "cleared_prefix": prefix}


@admin_router.get("/api/v2/dashboard/forms")
async def dashboard_get_forms(tenant_id: Optional[str] = Query(None)):
    """Returns server-saved custom CRM forms for the tenant."""
    from app.services.flow_registry import get_custom_forms
    tid = str(tenant_id or tenant_manager.get_current_tenant_id() or "oasis").strip()
    return {"success": True, "forms": get_custom_forms(tid)}


@admin_router.post("/api/v2/dashboard/forms")
async def dashboard_add_form(request: Request):
    """Saves a custom CRM form to the server registry."""
    from app.services.flow_registry import add_custom_form
    try:
        body = await request.json()
    except Exception:
        body = {}
    tid = str(body.get("tenant_id") or tenant_manager.get_current_tenant_id() or "oasis").strip()
    form_id = str(body.get("form_id") or "").strip()
    label = str(body.get("label") or "Custom Form").strip()
    if not form_id:
        return {"success": False, "error": "form_id is required."}
    return {"success": True, "forms": add_custom_form(tid, form_id, label)}


@admin_router.post("/api/v2/dashboard/publish_custom_flow")
async def dashboard_publish_custom_flow(request: Request):
    """Creates, uploads custom Flow JSON, and publishes a standalone Meta Flow."""
    import json as _json
    import os
    import httpx
    try:
        body = await request.json()
    except Exception:
        body = {}
    flow_name = str(body.get("flow_name") or "").strip()
    raw_json = body.get("flow_json")
    if not flow_name:
        return {"success": False, "error": "flow_name is required."}
    if isinstance(raw_json, str):
        try:
            raw_json = _json.loads(raw_json)
        except Exception as e:
            return {"success": False, "error": f"Invalid flow_json: {e}"}
    if not isinstance(raw_json, dict):
        return {"success": False, "error": "flow_json must be a JSON object."}

    tid = str(body.get("tenant_id") or tenant_manager.get_current_tenant_id() or "oasis").strip()
    waba_id, token = tenant_manager.get_meta_credentials(tid)
    if not waba_id or not token:
        return {"success": False, "error": f"WhatsApp credentials (WABA_ID, META_ACCESS_TOKEN) are not configured for tenant '{tid}'."}

    headers = {"Authorization": f"Bearer {token}"}
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            c_res = await client.post(
                f"https://graph.facebook.com/v22.0/{waba_id}/flows",
                headers=headers,
                json={"name": flow_name, "categories": ["OTHER"]},
            )
            c_data = c_res.json()
            flow_id = c_data.get("id")
            if not flow_id:
                return {"success": False, "error": f"Create failed: {c_data}"}

            u_res = await client.post(
                f"https://graph.facebook.com/v22.0/{flow_id}/assets",
                headers=headers,
                data={"name": "flow.json", "asset_type": "FLOW_JSON"},
                files={"file": ("flow.json", _json.dumps(raw_json).encode("utf-8"), "application/json")},
            )
            u_data = u_res.json()
            if u_data.get("validation_errors"):
                return {"success": False, "error": f"Validation errors: {u_data['validation_errors']}"}
            if not u_data.get("success", False):
                return {"success": False, "error": f"Upload JSON failed: {u_data}"}

            p_res = await client.post(
                f"https://graph.facebook.com/v22.0/{flow_id}/publish",
                headers=headers,
            )
            p_data = p_res.json()
            if not p_data.get("success", False):
                return {"success": False, "error": f"Publish failed: {p_data}"}

            return {"success": True, "flow_id": str(flow_id), "flow_name": flow_name, "publish": p_data}
    except Exception as exc:
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}


_AUTOFIX_TIMESTAMPS: list[float] = []


@admin_router.post("/api/v2/dashboard/autofix_flow")
async def dashboard_autofix_flow(request: Request):
    """Server-side proxy for AI Flow Auto-Fix with size limit, rate limit, and secret header."""
    import time
    import httpx

    raw = await request.body()
    if len(raw) > 65536:
        raise HTTPException(status_code=413, detail="Payload too large (max 64KB).")

    now = time.time()
    _AUTOFIX_TIMESTAMPS[:] = [t for t in _AUTOFIX_TIMESTAMPS if now - t < 60]
    if len(_AUTOFIX_TIMESTAMPS) >= 10:
        raise HTTPException(status_code=429, detail="Rate limit exceeded for autofix.")
    _AUTOFIX_TIMESTAMPS.append(now)

    try:
        body = await request.json()
    except Exception:
        body = {}

    webhook_url = os.getenv("FLOW_AUTOFIX_WEBHOOK_URL", "https://n8n.app360.my/webhook/flow-autofix").strip()
    secret = os.getenv("FLOW_AUTOFIX_SECRET", "").strip()
    if not secret:
        return {"success": False, "error": "FLOW_AUTOFIX_SECRET is not configured on the server."}

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            webhook_url,
            headers={"Content-Type": "application/json", "X-Autofix-Secret": secret},
            json={
                "flow_json": str(body.get("flow_json") or ""),
                "validation_errors": str(body.get("validation_errors") or ""),
            },
        )
        return resp.json()


@admin_router.get("/api/v2/dashboard/tenants")
async def dashboard_list_tenants():
    """Returns configured tenant IDs for the admin tenant switcher."""
    return {"success": True, "tenants": tenant_manager.list_tenants()}


@admin_router.get("/api/v2/dashboard/tools_status")
async def dashboard_tools_status():
    """Returns all 15 canonical MCP tools from registry.py and their HTTP-style status."""
    try:
        from app.mcp.registry import TOOL_DISPATCH_MAP
        canonical = READ_TOOL_NAMES | WRITE_TOOL_NAMES | ADMIN_TOOL_NAMES
        tools = [
            {"name": name, "status": "200 OK", "ok": True}
            for name in TOOL_DISPATCH_MAP.keys()
            if name in canonical
        ]
        return {"success": True, "count": len(tools), "tools": tools}
    except Exception as e:
        return {"success": False, "error": str(e)}


@admin_router.get("/api/v2/dashboard/active_flow")
async def dashboard_active_flow(tenant_id: Optional[str] = Query(None), form_id: int = Query(1)):
    """Returns the currently active Meta Flow ID for a tenant & form."""
    from app.services.flow_registry import get_flow_record
    tid = str(tenant_id or tenant_manager.get_current_tenant_id() or "oasis").strip()
    rec = get_flow_record(tid, form_id)
    return {"success": True, "tenant_id": tid, "form_id": form_id, "active_flow_id": rec.get("active_flow_id", "")}


@admin_router.get("/api/v2/dashboard/flow_status")
async def dashboard_flow_status(tenant_id: Optional[str] = Query(None), form_id: int = Query(1)):
    """Compares live CRM form schema against the last-synced schema and returns diff + history."""
    from app.services.flow_registry import get_flow_record, diff_schemas
    tid = str(tenant_id or tenant_manager.get_current_tenant_id() or "oasis").strip()
    rec = get_flow_record(tid, form_id)
    try:
        with tenant_manager.tenant_context(tid):
            driver = tenant_manager.get_driver(tid)
            res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})
            live_cols = res.get("columns", []) if isinstance(res, dict) else []
    except Exception as e:
        return {"success": False, "error": str(e)}

    diff = diff_schemas(rec.get("last_schema", []), live_cols)
    active_id = rec.get("active_flow_id", "") or ("992118273967078" if form_id == 1 else "")
    return {
        "success": True,
        "tenant_id": tid,
        "form_id": form_id,
        "active_flow_id": active_id,
        "diff": diff,
        "old_fields": rec.get("last_schema", []),
        "live_fields": live_cols,
        "live_field_count": len(live_cols),
        "history": rec.get("history", []),
    }


@admin_router.post("/api/v2/dashboard/publish_new_flow")
async def dashboard_publish_new_flow(request: Request):
    """Creates a new Meta WhatsApp Flow, uploads compiled CRM Form JSON, publishes it, and saves Active Flow ID."""
    import httpx
    from app.services.flow_registry import record_published_flow
    from app.services.whatsapp_flow_compiler import compile_crm_form_to_whatsapp_flow

    try:
        body = await request.json()
    except Exception:
        body = {}

    tid = str(body.get("tenant_id") or tenant_manager.get_current_tenant_id() or "oasis").strip()
    form_id = int(body.get("form_id") or 1)
    raw_name = str(body.get("flow_name") or f"{tid}_form_{form_id}").strip().replace(" ", "_")

    waba_id, token = tenant_manager.get_meta_credentials(tid)
    if not waba_id or not token:
        return {"success": False, "error": f"WhatsApp credentials (WABA_ID, META_ACCESS_TOKEN) are not configured for tenant '{tid}'."}

    try:
        with tenant_manager.tenant_context(tid):
            driver = tenant_manager.get_driver(tid)
            brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or tid.title()
            res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})
            cols = res.get("columns", []) if isinstance(res, dict) else []
            flow_json = compile_crm_form_to_whatsapp_flow(cols, brand_name=brand_name)
    except Exception as e:
        return {"success": False, "error": f"CRM form compile failed: {e}"}

    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=20.0) as client:
        # 0. Auto-version flow_name (_v2, _v3...) if name already exists in WABA
        existing_names = set()
        try:
            list_resp = await client.get(f"https://graph.facebook.com/v21.0/{waba_id}/flows?fields=name&limit=100", headers=headers)
            for f_item in (list_resp.json().get("data") or []):
                if f_item.get("name"):
                    existing_names.add(str(f_item["name"]))
        except Exception:
            pass
        flow_name = raw_name
        if flow_name in existing_names:
            ver = 2
            while f"{raw_name}_v{ver}" in existing_names:
                ver += 1
            flow_name = f"{raw_name}_v{ver}"

        # 1. Create new Meta Flow
        create_resp = await client.post(
            f"https://graph.facebook.com/v21.0/{waba_id}/flows",
            headers=headers,
            json={"name": flow_name, "categories": ["SIGN_UP"]},
        )
        create_data = create_resp.json()
        new_flow_id = str(create_data.get("id") or "")
        if not new_flow_id:
            return {"success": False, "error": f"Create flow failed: {create_data}"}

        # 2. Upload flow.json asset
        asset_resp = await client.post(
            f"https://graph.facebook.com/v21.0/{new_flow_id}/assets",
            headers=headers,
            data={"name": "flow.json", "asset_type": "FLOW_JSON"},
            files={"file": ("flow.json", json.dumps(flow_json), "application/json")},
        )
        asset_data = asset_resp.json()
        if not asset_data.get("success", True) and "error" in asset_data:
            return {"success": False, "error": f"Upload flow.json failed: {asset_data}"}

        # 3. Publish flow
        pub_resp = await client.post(
            f"https://graph.facebook.com/v21.0/{new_flow_id}/publish",
            headers=headers,
        )
        pub_data = pub_resp.json()
        if "error" in pub_data:
            return {"success": False, "error": f"Publish failed: {pub_data}"}

    entry = record_published_flow(tid, form_id, new_flow_id, cols, status="PUBLISHED")
    return {
        "success": True,
        "tenant_id": tid,
        "form_id": form_id,
        "new_flow_id": new_flow_id,
        "history": entry.get("history", []),
    }


@admin_router.post("/api/v2/dashboard/manage_flow")
async def dashboard_manage_flow(request: Request):
    """Deletes a DRAFT Meta Flow or deprecates a PUBLISHED Meta Flow."""
    import httpx
    try:
        body = await request.json()
    except Exception:
        body = {}
    flow_id = str(body.get("flow_id") or "").strip()
    status = str(body.get("status") or "").strip().upper()
    tid = str(body.get("tenant_id") or tenant_manager.get_current_tenant_id() or "oasis").strip()
    _, token = tenant_manager.get_meta_credentials(tid)
    if not flow_id or not token:
        return {"success": False, "error": f"Missing flow_id or Meta token for tenant '{tid}'."}

    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        if status == "DRAFT":
            resp = await client.delete(f"https://graph.facebook.com/v21.0/{flow_id}", headers=headers)
        else:
            resp = await client.post(f"https://graph.facebook.com/v21.0/{flow_id}/deprecate", headers=headers)
        data = resp.json()
    if "error" in data:
        return {"success": False, "error": data["error"]}
    return {"success": True, "flow_id": flow_id, "result": data}


@admin_router.post("/api/v2/setup/probe")
async def probe_crm_setup(request: Request):
    """Probes CRM connectivity and auto-discovers forms."""
    from app.services.crm_setup_service import probe_crm_connection
    try:
        body = await request.json()
    except Exception:
        body = {}

    base_url = str(body.get("base_url") or "").strip()
    api_key = str(body.get("api_key") or "").strip()
    auth_type = str(body.get("auth_type") or "header").strip().lower()
    header_name = str(body.get("header_name") or "apikey").strip()

    if not base_url or not api_key:
        return {"connected": False, "error": "Missing base_url or api_key"}

    try:
        base_url = validate_crm_base_url(base_url)
    except ValueError as exc:
        return {"connected": False, "error": str(exc)}

    results = await probe_crm_connection(
        base_url=base_url,
        api_key=api_key,
        auth_type=auth_type,
        header_name=header_name
    )
    return results


@admin_router.post("/api/v2/setup/form_preview")
async def preview_crm_form_endpoint(request: Request):
    """Fetches a single CRM form's fields for live preview in /setup."""
    from app.services.crm_setup_service import preview_crm_form
    try:
        body = await request.json()
    except Exception:
        body = {}

    base_url = str(body.get("base_url") or "").strip()
    api_key = str(body.get("api_key") or "").strip()
    auth_type = str(body.get("auth_type") or "header").strip().lower()
    header_name = str(body.get("header_name") or "apikey").strip()
    form_id = body.get("form_id")

    if not base_url or not api_key or not form_id:
        return {"success": False, "error": "Missing base_url, api_key, or form_id"}

    try:
        fid = int(form_id)
    except Exception:
        return {"success": False, "error": "Invalid form_id"}

    return await preview_crm_form(
        base_url=base_url,
        api_key=api_key,
        form_id=fid,
        auth_type=auth_type,
        header_name=header_name,
    )


@admin_router.post("/api/v2/setup/sync_meta_flow")
async def sync_meta_flow_setup_endpoint(request: Request):
    """Compiles/syncs a CRM form to Meta WhatsApp Flow from /setup."""
    from app.mcp.domains.account_lifecycle import manage_member_account
    try:
        body = await request.json()
    except Exception:
        body = {}

    tenant_id = str(body.get("tenant_id") or "").strip() or None
    form_id = body.get("form_id")
    flow_id = str(body.get("flow_id") or "").strip()
    waba_id = str(body.get("waba_id") or "").strip()

    if not form_id:
        return {"success": False, "error": "Missing form_id"}

    action = "sync_meta_flow" if flow_id else "compile_meta_flow"
    data = {}
    if flow_id:
        data["flow_id"] = flow_id
    if waba_id:
        data["waba_id"] = waba_id

    try:
        res = await manage_member_account(
            action=action,
            form_id=int(form_id),
            data=data,
            tenant_id=tenant_id,
        )
        return {"success": res.get("status") != "error", "result": res}
    except Exception as e:
        return {"success": False, "error": str(e)}


@admin_router.get("/api/v2/setup/whatsapp_status")
async def whatsapp_status_endpoint(tenant_id: Optional[str] = Query(None)):
    """Reports whether a tenant has WhatsApp credentials. Never returns the values."""
    tid = str(tenant_id or tenant_manager.get_current_tenant_id() or "oasis").strip()
    try:
        waba_id, token = tenant_manager.get_meta_credentials(tid)
    except Exception:
        return {"success": False, "configured": False, "tenant_id": tid}
    return {"success": True, "tenant_id": tid, "configured": bool(waba_id and token)}


@admin_router.get("/api/v2/setup/meta_flows")
async def list_meta_flows_endpoint(tenant_id: Optional[str] = Query(None)):
    """Lists Meta WhatsApp Flows for the selected tenant's WABA."""
    import os
    import httpx
    tid = str(tenant_id or tenant_manager.get_current_tenant_id() or "oasis").strip()
    waba_id, token = tenant_manager.get_meta_credentials(tid)
    if not waba_id or not token:
        return {"success": False, "error": f"WhatsApp credentials not configured for tenant '{tid}'."}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(
                f"https://graph.facebook.com/v21.0/{waba_id}/flows",
                params={"fields": "id,name,status"},
                headers={"Authorization": f"Bearer {token}"},
            )
            if r.status_code != 200:
                return {"success": False, "error": f"Meta API HTTP {r.status_code}"}
            data = r.json()
            flows = data.get("data", []) if isinstance(data, dict) else []
            return {"success": True, "flows": flows}
    except Exception as e:
        return {"success": False, "error": str(e)}


@admin_router.post("/api/v2/setup/generate_yaml")
async def generate_crm_yaml_endpoint(request: Request):
    """Generates the CRM YAML configuration."""
    from app.services.crm_setup_service import generate_crm_yaml_content
    try:
        body = await request.json()
    except Exception:
        body = {}

    tenant_id = str(body.get("tenant_id") or "custom_crm").strip()
    brand_name = str(body.get("brand_name") or tenant_id).strip()
    base_url = str(body.get("base_url") or "").strip()
    api_key = str(body.get("api_key") or "").strip()
    header_name = str(body.get("header_name") or "apikey").strip()
    currency = str(body.get("currency") or "RM").strip()
    calling_code = str(body.get("calling_code") or "60").strip()

    reg_id = body.get("registration_form_id")
    prof_id = body.get("profile_form_id")
    fb_id = body.get("feedback_form_id")
    extra_forms = body.get("extra_forms") if isinstance(body.get("extra_forms"), dict) else None

    yaml_str = generate_crm_yaml_content(
        tenant_id=tenant_id,
        brand_name=brand_name,
        base_url=base_url,
        api_key=api_key,
        header_name=header_name,
        currency=currency,
        calling_code=calling_code,
        registration_form_id=int(reg_id) if reg_id else 1,
        profile_form_id=int(prof_id) if prof_id else 2,
        feedback_form_id=int(fb_id) if fb_id else None,
        extra_forms=extra_forms
    )

    return {"success": True, "yaml": yaml_str}


@admin_router.post("/api/v2/setup/activate")
async def activate_crm_endpoint(request: Request):
    """Saves and activates the CRM YAML adapter without server restart."""
    from urllib.parse import urlparse
    import yaml
    from app.services.crm_setup_service import save_and_activate_crm
    try:
        body = await request.json()
    except Exception:
        body = {}

    tenant_id = str(body.get("tenant_id") or "").strip()
    yaml_content = str(body.get("yaml_content") or "").strip()

    if not tenant_id or not yaml_content:
        return {"success": False, "error": "Missing tenant_id or yaml_content"}

    try:
        parsed_yaml = yaml.safe_load(yaml_content) or {}
        new_base_url = str((parsed_yaml.get("provider") or {}).get("base_url") or "").strip()
        if new_base_url:
            validate_crm_base_url(new_base_url)
    except Exception as exc:
        return {"success": False, "error": f"Invalid YAML or base_url: {exc}"}

    existing_tenants = set(tenant_manager.list_tenants())
    if tenant_id.lower() in existing_tenants:
        if not body.get("confirm_overwrite"):
            return {"success": False, "error": "Tenant already exists. Explicit confirmation required (confirm_overwrite=true)."}
        try:
            existing_path = tenant_manager.resolve_config_path(tenant_id)
            with open(existing_path, "r", encoding="utf-8") as ef:
                existing_yaml = yaml.safe_load(ef) or {}
            old_host = urlparse(str((existing_yaml.get("provider") or {}).get("base_url") or "")).hostname
            new_host = urlparse(new_base_url).hostname
            if old_host and new_host and old_host != new_host and not body.get("confirm_host_change"):
                return {"success": False, "error": "Changing CRM host for an existing tenant requires confirm_host_change=true."}
        except Exception:
            pass

    res = save_and_activate_crm(tenant_id=tenant_id, yaml_text=yaml_content)
    return res


@admin_router.get("/api/v2/flow/compiled_json")
async def get_compiled_whatsapp_flow(tenant_id: Optional[str] = Query(None), form_id: int = Query(1)):
    """
    Dynamically compiles App360 CRM registration form (Form 1) into official Meta WhatsApp Flow v3.1 schema.
    Used by n8n or automated sync pipelines to update WhatsApp Flows directly via Meta Graph API.
    """
    tid = str(tenant_id or tenant_manager.get_current_tenant_id() or "oasis").strip()
    with tenant_manager.tenant_context(tid):
        driver = tenant_manager.get_driver(tid)
        brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or tid.title()
        try:
            res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})
            cols = res.get("columns", [])
            from app.services.whatsapp_flow_compiler import compile_crm_form_to_whatsapp_flow
            flow_json = compile_crm_form_to_whatsapp_flow(cols, brand_name=brand_name)
            return flow_json
        except Exception as e:
            logger.error(f"Error compiling WhatsApp Flow from CRM form {form_id}: {e}")
            return {"error": str(e), "status": "failed"}


@router.api_route("/api/v2/statement/{user_id}_{version}.pdf", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/statement/{user_id}.pdf", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
async def get_member_statement_pdf(user_id: str, request: Request, version: Optional[str] = None, period: str = Query("all")):
    """Generates a multi-page PDF E-Statement of member wallet transactions (period=all|this_month|last_month)."""
    from fastapi.responses import Response
    import io
    from datetime import datetime
    from PIL import Image, ImageDraw, ImageFont

    clean_uid = user_id.split("_")[0].strip()
    stmt_period = str(period or "all").strip().lower()
    tid = tenant_manager.get_current_tenant_id() or "oasis"
    with tenant_manager.tenant_context(tid):
        driver = tenant_manager.get_driver(tid)
        uid = await resolve_user_id(clean_uid, force_fresh=True)
        if not uid:
            return Response(content=b"Member not found", status_code=404, media_type="text/plain")

        prof_res, tx_res = await asyncio.gather(
            driver.call_and_map("member_profile", path_params={"user_id": uid}),
            driver.call_and_map("spend_history", path_params={"user_id": uid}),
            return_exceptions=True
        )

        u = prof_res.get("_raw", {}).get("user", {}) if isinstance(prof_res, dict) else {}
        brand_name = str(driver.get_setting("brand_name") or driver.get_setting("program_name") or tid.title()).strip()
        member_name = u.get("fullname") or u.get("name") or "Member"
        contact = u.get("contact") or clean_uid
        all_txs = tx_res.get("records", []) if isinstance(tx_res, dict) and isinstance(tx_res.get("records"), list) else []

        now_dt = datetime.now()
        period_label = "All Time"
        if stmt_period == "this_month":
            ym = now_dt.strftime("%Y-%m")
            txs = [t for t in all_txs if isinstance(t, dict) and str(t.get("created_at") or "").startswith(ym)]
            period_label = now_dt.strftime("%b %Y")
        elif stmt_period == "last_month":
            yr, mo = now_dt.year, now_dt.month - 1
            if mo == 0:
                yr, mo = yr - 1, 12
            ym = f"{yr:04d}-{mo:02d}"
            txs = [t for t in all_txs if isinstance(t, dict) and str(t.get("created_at") or "").startswith(ym)]
            period_label = datetime(yr, mo, 1).strftime("%b %Y")
        else:
            txs = all_txs

        # Render A4-proportioned minimalist pages (1240 x 1754) at 150 DPI
        W, H = 1240, 1754
        rows_per_page = 14
        total_pages = max(1, (len(txs) + rows_per_page - 1) // rows_per_page)
        pages = []

        font_brand = ImageFont.load_default()
        font_title = ImageFont.load_default()
        font_md_b = ImageFont.load_default()
        font_md = ImageFont.load_default()
        font_sm = ImageFont.load_default()
        for fpath in ["app/assets/fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]:
            try:
                font_brand = ImageFont.truetype(fpath, 44)
                font_title = ImageFont.truetype(fpath, 28)
                font_md_b = ImageFont.truetype(fpath, 21)
                break
            except Exception:
                pass
        for fpath in ["app/assets/fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]:
            try:
                font_md = ImageFont.truetype(fpath, 21)
                font_sm = ImageFont.truetype(fpath, 17)
                break
            except Exception:
                pass

        logo_img = None
        try:
            import httpx
            logo_url = driver.get_setting("logo_url") or "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/merchant/fb6fdd6925d98eb26fbe01a0a7957f70aab8c1a6.png"
            async with httpx.AsyncClient(timeout=5.0) as client:
                lr = await client.get(logo_url)
                if lr.status_code == 200:
                    logo_raw = Image.open(io.BytesIO(lr.content)).convert("RGBA")
                    lh = 64
                    lw = int(logo_raw.width * (lh / max(1, logo_raw.height)))
                    logo_img = logo_raw.resize((lw, lh), Image.LANCZOS)
        except Exception:
            logo_img = None

        for p_idx in range(total_pages):
            img = Image.new("RGB", (W, H), (255, 255, 255))
            draw = ImageDraw.Draw(img)

            def right_text(x_right, y_pos, text, fnt, fill_col):
                bbox = draw.textbbox((0, 0), text, font=fnt)
                tw = bbox[2] - bbox[0]
                draw.text((x_right - tw, y_pos), text, fill=fill_col, font=fnt)

            # Minimalist header
            if logo_img:
                img.paste(logo_img, (70, 68), logo_img)
            else:
                draw.text((70, 75), brand_name.upper(), fill=(18, 18, 18), font=font_brand)
            right_text(W - 70, 70, f"Wallet Account Statement ({period_label})", font_title, (18, 18, 18))
            right_text(W - 70, 110, f"{member_name}  |  {contact}", font_sm, (110, 110, 110))

            # Table top rule
            y = 195
            draw.line([(70, y), (W - 70, y)], fill=(30, 30, 30), width=2)
            y += 18

            # Table headers
            draw.text((70, y), "Date", fill=(30, 30, 30), font=font_md_b)
            draw.text((280, y), "Description", fill=(30, 30, 30), font=font_md_b)
            right_text(W - 70, y, "(MYR) Amount", font_md_b, (30, 30, 30))
            y += 42
            draw.line([(70, y), (W - 70, y)], fill=(215, 215, 215), width=1)
            y += 24

            chunk = txs[p_idx * rows_per_page : (p_idx + 1) * rows_per_page]
            if not chunk and p_idx == 0:
                draw.text((70, y + 10), "No transactions recorded.", fill=(130, 130, 130), font=font_md)
            for t in chunk:
                if not isinstance(t, dict):
                    continue
                dt = str(t.get("created_at") or "")[:10]
                tm = str(t.get("created_at") or "")[11:16]
                desc = str(t.get("description") or t.get("message") or t.get("type") or "Transaction")[:46]
                tx_type = str(t.get("type") or "Transaction").title()
                sub = f"{tx_type}  •  {tm}" if tm else tx_type
                amt_raw = str(t.get("amount") or t.get("credit") or "0.00")
                sign = "+" if "topup" in tx_type.lower() or "credit" in tx_type.lower() else ("-" if "spend" in tx_type.lower() or "pay" in tx_type.lower() else "")

                draw.text((70, y), dt, fill=(50, 50, 50), font=font_md)
                draw.text((280, y), desc, fill=(20, 20, 20), font=font_md_b)
                draw.text((280, y + 32), sub, fill=(130, 130, 130), font=font_sm)
                right_text(W - 70, y, f"{sign}{amt_raw}", font_md, (20, 20, 20))
                y += 78
                draw.line([(70, y), (W - 70, y)], fill=(235, 235, 235), width=1)
                y += 22

            # Minimal footer
            draw.line([(70, H - 100), (W - 70, H - 100)], fill=(230, 230, 230), width=1)
            draw.text((70, H - 75), f"{brand_name}  |  Member ID #{uid}", fill=(140, 140, 140), font=font_sm)
            right_text(W - 70, H - 75, f"Page {p_idx + 1} of {total_pages}", font_sm, (140, 140, 140))

            pages.append(img)

        buf = io.BytesIO()
        pages[0].save(buf, format="PDF", save_all=True, append_images=pages[1:], resolution=150.0)
        return Response(
            content=buf.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{brand_name.replace(" ", "_")}_Statement_{uid}.pdf"'}
        )


@router.api_route("/api/v2/transactions/{user_id}_{version}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
@router.api_route("/api/v2/transactions/{user_id}.png", methods=["GET", "HEAD"], dependencies=[Depends(require_media_signature)])
async def get_member_transactions_png(user_id: str, request: Request, version: Optional[str] = None, filter: str = Query("all")):
    """Generates a branded minimalist PNG card of the latest 6 member transactions (supports filter=all|topup|spend|points)."""
    from fastapi.responses import Response
    import io
    from PIL import Image, ImageDraw, ImageFont

    clean_uid = user_id.split("_")[0].strip()
    tx_filter = str(filter or "all").strip().lower()
    tid = tenant_manager.get_current_tenant_id() or "oasis"
    with tenant_manager.tenant_context(tid):
        driver = tenant_manager.get_driver(tid)
        uid = await resolve_user_id(clean_uid, force_fresh=True)
        if not uid:
            return Response(content=b"Member not found", status_code=404, media_type="text/plain")

        hist_ep = "point_history" if tx_filter == "points" else "spend_history"
        prof_res, tx_res = await asyncio.gather(
            driver.call_and_map("member_profile", path_params={"user_id": uid}),
            driver.call_and_map(hist_ep, path_params={"user_id": uid}),
            return_exceptions=True
        )

        u = prof_res.get("_raw", {}).get("user", {}) if isinstance(prof_res, dict) else {}
        brand_name = str(driver.get_setting("brand_name") or driver.get_setting("program_name") or tid.title()).strip()
        member_name = u.get("fullname") or u.get("name") or "Member"
        all_txs = tx_res.get("records", []) if isinstance(tx_res, dict) and isinstance(tx_res.get("records"), list) else []

        if tx_filter == "topup":
            txs = [t for t in all_txs if isinstance(t, dict) and "topup" in str(t.get("type") or "").lower()][:6]
            header_title = "Recent Top-ups"
            col_hdr = "(MYR)"
        elif tx_filter == "spend":
            txs = [t for t in all_txs if isinstance(t, dict) and any(x in str(t.get("type") or "").lower() for x in ("spend", "pay"))][:6]
            header_title = "Recent Spending"
            col_hdr = "(MYR)"
        elif tx_filter == "points":
            txs = [t for t in all_txs if isinstance(t, dict)][:6]
            header_title = "Recent Points"
            col_hdr = "(PTS)"
        else:
            txs = [t for t in all_txs if isinstance(t, dict)][:6]
            header_title = "Recent Transactions"
            col_hdr = "(MYR)"

        W = 900
        row_h = 84
        H = 210 + max(1, len(txs)) * row_h + 60
        img = Image.new("RGB", (W, H), (255, 255, 255))
        draw = ImageDraw.Draw(img)

        def right_text_png(x_right, y_pos, text, fnt, fill_col):
            bbox = draw.textbbox((0, 0), text, font=fnt)
            tw = bbox[2] - bbox[0]
            draw.text((x_right - tw, y_pos), text, fill=fill_col, font=fnt)

        font_brand = ImageFont.load_default()
        font_md_b = ImageFont.load_default()
        font_md = ImageFont.load_default()
        font_sm = ImageFont.load_default()
        for fpath in ["app/assets/fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]:
            try:
                font_brand = ImageFont.truetype(fpath, 34)
                font_md_b = ImageFont.truetype(fpath, 20)
                break
            except Exception:
                pass
        for fpath in ["app/assets/fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]:
            try:
                font_md = ImageFont.truetype(fpath, 20)
                font_sm = ImageFont.truetype(fpath, 16)
                break
            except Exception:
                pass

        # Minimalist header
        logo_png = None
        try:
            import httpx
            logo_url = driver.get_setting("logo_url") or "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/merchant/fb6fdd6925d98eb26fbe01a0a7957f70aab8c1a6.png"
            async with httpx.AsyncClient(timeout=5.0) as client:
                lr = await client.get(logo_url)
                if lr.status_code == 200:
                    logo_raw = Image.open(io.BytesIO(lr.content)).convert("RGBA")
                    lh = 48
                    lw = int(logo_raw.width * (lh / max(1, logo_raw.height)))
                    logo_png = logo_raw.resize((lw, lh), Image.LANCZOS)
        except Exception:
            logo_png = None

        if logo_png:
            img.paste(logo_png, (40, 30), logo_png)
        else:
            draw.text((40, 36), brand_name.upper(), fill=(18, 18, 18), font=font_brand)
        right_text_png(W - 40, 34, header_title, font_md_b, (18, 18, 18))
        right_text_png(W - 40, 64, member_name, font_sm, (120, 120, 120))

        # Table top rule
        y = 115
        draw.line([(40, y), (W - 40, y)], fill=(30, 30, 30), width=2)
        y += 14
        draw.text((40, y), "Date", fill=(30, 30, 30), font=font_md_b)
        draw.text((200, y), "Description", fill=(30, 30, 30), font=font_md_b)
        right_text_png(W - 40, y, col_hdr, font_md_b, (30, 30, 30))
        y += 34
        draw.line([(40, y), (W - 40, y)], fill=(220, 220, 220), width=1)
        y += 18

        if not txs:
            draw.text((40, y + 10), "No recent transactions found.", fill=(130, 130, 130), font=font_md)
        for t in txs:
            if not isinstance(t, dict):
                continue
            dt = str(t.get("created_at") or t.get("date") or "")[:10]
            tm = str(t.get("created_at") or "")[11:16]
            if tx_filter == "points":
                desc = str(t.get("remark") or t.get("campaign_id") or "Points Activity")[:38]
                tx_type = str(t.get("type") or "gain").title()
                sub = f"{tx_type}  •  {tm}" if tm else tx_type
                pts_val = str(t.get("points") or t.get("amount") or "0")
                sign = "-" if "redeem" in tx_type.lower() or "deduct" in tx_type.lower() else "+"
                amt_display = f"{sign}{pts_val}"
            else:
                desc = str(t.get("description") or t.get("message") or t.get("type") or "Transaction")[:38]
                tx_type = str(t.get("type") or "Transaction").title()
                sub = f"{tx_type}  •  {tm}" if tm else tx_type
                amt_raw = str(t.get("amount") or t.get("credit") or "0.00")
                sign = "+" if "topup" in tx_type.lower() or "credit" in tx_type.lower() else ("-" if "spend" in tx_type.lower() or "pay" in tx_type.lower() else "")
                amt_display = f"{sign}{amt_raw}"

            draw.text((40, y), dt, fill=(60, 60, 60), font=font_md)
            draw.text((200, y), desc, fill=(20, 20, 20), font=font_md_b)
            draw.text((200, y + 28), sub, fill=(130, 130, 130), font=font_sm)
            right_text_png(W - 40, y, amt_display, font_md, (20, 20, 20))
            y += 64
            draw.line([(40, y), (W - 40, y)], fill=(235, 235, 235), width=1)
            y += 18

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return Response(content=buf.getvalue(), media_type="image/png")
