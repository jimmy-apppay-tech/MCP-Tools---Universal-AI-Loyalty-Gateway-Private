"""
FastAPI Routes for:
1. Standard MCP JSON-RPC 2.0 endpoint (/mcp)
2. Remote Server-Sent Events (/sse, /mcp/messages)
3. Direct Helper (/api/mcp_runner) for legacy Postman compatibility
"""

import json
import time
import httpx
import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, Request, HTTPException, Depends, Response
from sse_starlette.sse import EventSourceResponse
from app.mcp.tools import TOOL_SCHEMAS, execute_tool
from app.mcp.registry import CONSOLIDATED_TOOL_SCHEMAS, execute_consolidated_tool
from app.core.config import settings
from app.core.audit_ledger import audit_ledger
from app.services.tenant_manager import tenant_manager
from app.services.card_renderer import render_stamp_card, render_member_qr_badge, render_voucher_card
from app.mcp.utils.resolver import resolve_user_id

logger = logging.getLogger("mcp_server")
router = APIRouter()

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
    # If keys are defined, verify. Allow development flexibility if testing locally
    if allowed and token and token not in allowed and settings.ENVIRONMENT == "production":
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
@router.get("/api/stamp_card/{user_id}.png")
async def get_visual_stamp_card(user_id: str):
    driver = tenant_manager.get_driver()
    actual_uid = await resolve_user_id(user_id) or user_id

    # 1. Fetch dynamic profile details (name, etc.)
    profile_data = {}
    try:
        profile_data = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
    except Exception as e:
        logger.warning(f"Could not load member profile for stamp card: {e}")

    member_name = profile_data.get("fullname") or "Valued Member"

    # 2. Fetch live stamp progress and photo from CRM (strictly dynamic)
    current_stamps = 0
    stamp_img_data = None
    try:
        stamps_res = await driver.call_and_map("stamp_card", query_params={"user_id": actual_uid, "status": "available"})
        raw_stamps = stamps_res.get("stamps", []) if isinstance(stamps_res, dict) else []
        if isinstance(raw_stamps, list):
            current_stamps = len(raw_stamps)
            # Fetch photo from first available stamp
            for s in raw_stamps:
                if isinstance(s, dict) and s.get("filename"):
                    fn = s["filename"]
                    img_url = f"https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/{fn}"
                    try:
                        async with httpx.AsyncClient(timeout=6.0) as client:
                            resp = await client.get(img_url)
                            if resp.status_code == 200:
                                stamp_img_data = resp.content
                                break
                    except Exception as img_err:
                        logger.warning(f"Failed to fetch stamp image {img_url}: {img_err}")
    except Exception as e:
        logger.warning(f"Could not query stamp counts: {e}")

    # Fallback to general stamp reward photo if member has 0 stamps yet
    if not stamp_img_data:
        try:
            gen_res = await driver.call_endpoint("stamp_card", query_params={"status": "available"})
            gen_stamps = gen_res.get("rewards", {}).get("data", []) if isinstance(gen_res, dict) else []
            for s in gen_stamps:
                if isinstance(s, dict) and s.get("filename"):
                    fn = s["filename"]
                    img_url = f"https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/{fn}"
                    try:
                        async with httpx.AsyncClient(timeout=6.0) as client:
                            resp = await client.get(img_url)
                            if resp.status_code == 200:
                                stamp_img_data = resp.content
                                break
                    except Exception:
                        pass
        except Exception as e:
            logger.warning(f"Could not query general stamp image: {e}")

    # 3. Pull brand theming & reward settings dynamically from tenant settings (Zero hardcoding)
    brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name", "Loyalty")
    primary_color = driver.get_setting("brand_color_primary", "#064e3b")
    accent_color = driver.get_setting("brand_color_accent", "#f59e0b")
    reward_text = driver.get_setting("stamp_reward_text", "COLLECT 10 STAMPS FOR A SPECIAL GIFT")
    target_stamps = int(driver.get_setting("stamp_target_count", 10))

    img_buffer = render_stamp_card(
        brand_name=brand_name,
        member_name=member_name,
        member_id=str(actual_uid),
        current_stamps=current_stamps,
        target_stamps=target_stamps,
        reward_text=reward_text,
        primary_color_hex=primary_color,
        accent_color_hex=accent_color,
        card_bg_hex="#FFFFFF",
        stamp_img_data=stamp_img_data
    )

    return Response(content=img_buffer.getvalue(), media_type="image/png", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

# ------------------------------------------------------------------------------
# Universal Branded Member QR Pass Badge (Table-Tent / Counter Badge)
# ------------------------------------------------------------------------------
@router.get("/api/member_qr/{user_id}.png")
async def get_visual_member_qr_badge(user_id: str):
    driver = tenant_manager.get_driver()
    actual_uid = await resolve_user_id(user_id) or user_id

    # 1. Fetch dynamic profile details
    profile_data = {}
    try:
        profile_data = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
    except Exception as e:
        logger.warning(f"Could not load member profile for QR badge: {e}")

    member_name = profile_data.get("fullname") or "Valued Member"

    # 2. Extract or build official CRM qrc.tf token
    ref_code = profile_data.get("referral_code") or "MEMBER"
    crm_qr = profile_data.get("qr_code") or f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}/10000000000{actual_uid}"

    # 3. Pull brand theming dynamically from tenant settings (Zero hardcoding)
    brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name", "Loyalty")

    img_buffer = render_member_qr_badge(
        brand_name=brand_name,
        member_name=member_name,
        member_id=str(actual_uid),
        qr_data=crm_qr,
        header_bg="#FFFFFF",
        badge_bg="#F3F4F6"
    )

    return Response(content=img_buffer.getvalue(), media_type="image/png", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})


# ------------------------------------------------------------------------------
# Universal Visual Loyalty Voucher Card Generator (WHAMP-Style Ticket/Coupon)
# ------------------------------------------------------------------------------
@router.get("/api/voucher_card/{user_id}.png")
async def get_visual_voucher_card(user_id: str, voucher_id: Optional[str] = None):
    driver = tenant_manager.get_driver()
    actual_uid = await resolve_user_id(user_id) or user_id

    # 1. Fetch dynamic profile details
    profile_data = {}
    try:
        profile_data = await driver.call_and_map("member_profile", path_params={"user_id": actual_uid})
    except Exception as e:
        logger.warning(f"Could not load member profile for voucher card: {e}")
    member_name = profile_data.get("fullname") or "Valued Member"

    # 2. Fetch active vouchers for this member
    active_vouchers = []
    try:
        v_res = await driver.call_and_map("user_vouchers", path_params={"user_id": actual_uid})
        raw_v = v_res.get("records", []) if isinstance(v_res, dict) else []
        if isinstance(raw_v, list):
            for v in raw_v:
                if not isinstance(v, dict):
                    continue
                # Exclude stamps
                if str(v.get("type") or "").strip().lower() == "stamp":
                    continue
                if str(v.get("status") or "").lower() == "active":
                    active_vouchers.append(v)
    except Exception as e:
        logger.warning(f"Could not load member vouchers: {e}")

    target_voucher = None
    if active_vouchers:
        if voucher_id:
            for v in active_vouchers:
                if str(v.get("id")) == str(voucher_id) or str(v.get("voucher_code")) == str(voucher_id):
                    target_voucher = v
                    break
        if not target_voucher:
            target_voucher = active_vouchers[0]

    voucher_title = "EXCLUSIVE MEMBER VOUCHER"
    voucher_code = "OASIS-PASS"
    voucher_value = "RM 1.00"
    subtitle = "ON YOUR NEXT ORDER"
    expires_at = "4 Dec 2026"
    voucher_img_data = None

    if target_voucher:
        voucher_title = target_voucher.get("title") or "REWARD VOUCHER"
        voucher_code = target_voucher.get("voucher_code") or target_voucher.get("code") or f"VCH-{target_voucher.get('id')}"
        
        raw_val = target_voucher.get("value")
        if raw_val is not None:
            raw_str = str(raw_val).strip()
            if "%" in raw_str:
                voucher_value = raw_str
            else:
                try:
                    f_val = float(raw_str)
                    voucher_value = f"RM {f_val:.2f}"
                except Exception:
                    voucher_value = f"RM {raw_str}"
        
        exp_raw = target_voucher.get("expires_at") or target_voucher.get("expire_at")
        if exp_raw:
            try:
                from datetime import datetime
                dt = datetime.strptime(str(exp_raw)[:10], "%Y-%m-%d")
                months = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
                expires_at = f"{dt.day} {months[dt.month]} {dt.year}"
            except Exception:
                expires_at = str(exp_raw)[:10]

        # 3. Dynamic photo fetching from CRM
        cid = target_voucher.get("campaign_id")
        rid = target_voucher.get("reward_id")
        
        if cid:
            try:
                c_res = await driver.call_and_map("campaign_details", path_params={"campaign_id": cid})
                camp = c_res.get("campaign", {}) if isinstance(c_res, dict) else {}
                img_candidate = camp.get("image")
                post_id = camp.get("post_id")

                if not img_candidate and post_id:
                    base_url = driver.base_url
                    async with httpx.AsyncClient(timeout=4.0) as client:
                        p_resp = await client.get(f"{base_url}/post/details/{post_id}", headers=driver.headers)
                        if p_resp.status_code == 200:
                            p_obj = p_resp.json().get("post", {})
                            p_img = p_obj.get("image")
                            if isinstance(p_img, dict):
                                img_candidate = p_img.get("src") or p_img.get("filename")

                if img_candidate:
                    if not str(img_candidate).startswith("http"):
                        img_candidate = f"https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/{img_candidate}"
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        resp = await client.get(img_candidate)
                        if resp.status_code == 200:
                            voucher_img_data = resp.content
            except Exception as e:
                logger.warning(f"Error fetching dynamic voucher photo: {e}")

        if not voucher_img_data and rid:
            try:
                base_url = driver.base_url
                async with httpx.AsyncClient(timeout=4.0) as client:
                    r_resp = await client.get(f"{base_url}/post/reward?per_page=30", headers=driver.headers)
                    if r_resp.status_code == 200:
                        posts = r_resp.json().get("posts", {}).get("data", [])
                        for p in posts:
                            p_img = p.get("image")
                            if isinstance(p_img, dict) and (p_img.get("src") or p_img.get("filename")):
                                img_url = p_img.get("src") or f"https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/{p_img.get('filename')}"
                                fetch_resp = await client.get(img_url)
                                if fetch_resp.status_code == 200:
                                    voucher_img_data = fetch_resp.content
                                    break
            except Exception as e:
                logger.warning(f"Error checking reward post images: {e}")

    # 4. Dynamic branding
    brand_name = driver.get_setting("brand_name") or driver.get_setting("program_name") or driver.provider.get("name", "Loyalty")
    primary_color = driver.get_setting("brand_color_primary", "#1B4D3E")
    accent_color = driver.get_setting("brand_color_accent", "#D97706")

    img_buffer = render_voucher_card(
        brand_name=brand_name,
        voucher_title=voucher_title,
        voucher_value=voucher_value,
        voucher_code=voucher_code,
        subtitle=subtitle,
        expires_at=expires_at,
        member_name=member_name,
        primary_color_hex=primary_color,
        accent_color_hex=accent_color,
        voucher_img_data=voucher_img_data
    )

    return Response(content=img_buffer.getvalue(), media_type="image/png", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

# ------------------------------------------------------------------------------
# 1. Official MCP JSON-RPC 2.0 Endpoint
# ------------------------------------------------------------------------------
@router.post("/mcp")
async def mcp_jsonrpc_endpoint(request: Request, client_key: str = Depends(verify_client_key)):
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
                    "name": "Oasis-Universal-Loyalty-MCP-Server",
                    "version": "2.0.0",
                    "architecture": "8-Consolidated-Enterprise-Suite"
                }
            }
        }

    # List Tools (Serves the 8 Consolidated Schemas)
    elif method == "tools/list":
        tools_list = CONSOLIDATED_TOOL_SCHEMAS if ACTIVE_TOOL_MODE == "consolidated" else TOOL_SCHEMAS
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
        arguments = params.get("arguments", {})
        tenant_id = request.headers.get("X-Tenant-ID", "oasis")
        client_ip = request.client.host if request.client else "127.0.0.1"
        user_id = arguments.get("user_id") or arguments.get("data", {}).get("contact") or ""
        
        t0 = time.time()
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
async def mcp_messages_post(request: Request):
    """
    Target endpoint where SSE clients post their JSON-RPC requests.
    """
    return await mcp_jsonrpc_endpoint(request)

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
        
    phone = str(body.get("phone") or request.query_params.get("phone") or "").strip()
    
    if not phone:
        return {"status": "error", "message": "Phone number is required to reset session."}
        
    from app.core.cache import cache_manager
    new_epoch = cache_manager.increment_session_epoch(phone)
    # Clear any residual simulation keys
    cache_manager.delete(f"sim_guest:{phone}")
    
    reply = (
        "🔄 *Session Reset Successfully!*\n\n"
        "Your chat memory has been cleared. Hello! Welcome to Oasis Loyalty Club. How can I assist you today?"
    )
        
    return {
        "status": "success",
        "phone": phone,
        "session_epoch": new_epoch,
        "output": reply,
        "message": reply
    }

@router.api_route("/api/mcp_runner", methods=["GET", "POST"])
async def mcp_runner(
    request: Request,
    tool: Optional[str] = None,
    args: Optional[str] = None,
    contact: Optional[str] = None,
    name: Optional[str] = None,
    action: Optional[str] = None
):
    tool_name = tool
    arguments = {}
    body = {}

    if request.method == "POST":
        try:
            body = await request.json()
            logger.info(f"===> Incoming mcp_runner POST body: {body}")
            tool_name = body.get("tool") or tool_name
            arguments = body.get("args") or arguments
            contact = body.get("contact") or contact
            name = body.get("name") or name
            action = body.get("action") or action
        except Exception as e:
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

    gender = request.query_params.get("gender")
    birthday = request.query_params.get("birthday")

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
    if contact:
        clean_contact = str(contact).replace("-", "").replace(" ", "").replace("+", "").strip()
        if clean_contact.startswith("0"):
            clean_contact = "60" + clean_contact[1:]
        elif not clean_contact.startswith("60"):
            clean_contact = "60" + clean_contact

        arguments["user_id"] = clean_contact
        arguments["data"] = {
            "fullname": name or "New Member",
            "contact": clean_contact,
            "gender": gender or "male",
            "birthday": birthday or "2000-01-01",
            "state_code": "MY-14",
            "password": "Password123!",
            "password_confirm": "Password123!",
            # Anti-Activation Flags: Prevent Oasis from auto-generating physical cards!
            "card_status": "inactive",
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

    # Smart default: If tool is missing or empty, default to get_member_profile
    if not tool_name:
        tool_name = "get_member_profile"

    # Zero-Trust Authorization:
    # Authenticated transport identity (header or top-level request parameter) strictly overrides LLM hallucinated user_id!
    verified_caller = (
        request.headers.get("x-verified-phone")
        or request.headers.get("x-user-id")
        or request.query_params.get("contact")
        or request.query_params.get("user_id")
        or (body.get("user_id") if isinstance(body, dict) else None)
        or (body.get("contact") if isinstance(body, dict) else None)
    )
    if verified_caller:
        clean_verified = str(verified_caller).replace("-", "").replace(" ", "").replace("+", "").strip()
        if clean_verified.startswith("0"):
            clean_verified = "60" + clean_verified[1:]
        elif not clean_verified.startswith("60") and len(clean_verified) >= 9:
            clean_verified = "60" + clean_verified

        # Force immutable caller binding for all sensitive user operations
        arguments["user_id"] = clean_verified
        if "data" in arguments and isinstance(arguments["data"], dict):
            arguments["data"]["contact"] = clean_verified

    logger.info(f"mcp_runner invoking tool='{tool_name}' with verified caller='{arguments.get('user_id')}' and args={arguments}")

    try:
        if ACTIVE_TOOL_MODE == "consolidated":
            res = await execute_consolidated_tool(tool_name, arguments)
            if res.get("status") == "error" and "Unknown tool" in res.get("message", ""):
                res = await execute_tool(tool_name, arguments)
            return res
        else:
            return await execute_tool(tool_name, arguments)
    except Exception as e:
        logger.error(f"Error executing tool {tool_name}: {e}", exc_info=True)
        return {
            "status": "error",
            "tool": tool_name,
            "message": str(e),
            "hint": "Check that all required arguments (e.g. user_id) were provided in args."
        }
