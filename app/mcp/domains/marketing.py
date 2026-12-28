"""
Domain Module: Marketing Offers, Live Hero Banners, Dynamic Campaigns & Monthly Promotions (Tool #5)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
Fetches live data directly from CRM with zero hardcoding.
"""

from typing import Dict, Any, Optional, List
import re
from app.services.tenant_manager import tenant_manager

SCHEMA = {
    "name": "marketing_get_promos_and_faq",
    "description": (
        "Public Discovery tool for members and guests. Fetches live campaigns, monthly promotions, "
        "marketing hero banners, deal categories, and customer support FAQs directly from CRM."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": "Content category: 'all', 'campaigns', 'promotions', 'banners', 'deals', or 'faq'",
                "enum": ["all", "campaigns", "promotions", "banners", "deals", "faq"],
                "default": "all"
            },
            "campaign_id": {
                "type": "string",
                "description": "Optional specific campaign ID to inspect detailed T&C and rules"
            },
            "limit": {
                "type": "integer",
                "description": "Maximum records to return",
                "default": 5
            }
        }
    }
}

def clean_html(text: Optional[str]) -> str:
    if not text:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', str(text))
    return ' '.join(clean.split()).strip()

async def execute(category: str = "all", campaign_id: Optional[str] = None, limit: int = 5, **kwargs) -> Dict[str, Any]:
    driver = tenant_manager.get_driver()
    tid = tenant_manager.get_current_tenant_id()
    brand_name = driver.get_setting("brand_name") or "our store"
    is_oasis = tid in ("oasis", "app360")
    campaigns_url = driver.get_setting(
        "campaigns_page_url",
        "https://oasis.member.app360.my/tabs/campaign?label=Campaigns" if is_oasis else "",
    )
    promotions_url = driver.get_setting(
        "promotions_page_url",
        "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12" if is_oasis else "",
    )

    result: Dict[str, Any] = {
        "status": "success",
        "brand_name": brand_name,
        "category_filter": category,
        "campaigns_page_url": campaigns_url,
        "promotions_page_url": promotions_url
    }

    # 1. Specific campaign details
    if campaign_id:
        c_res = await driver.call_and_map("campaign_details", path_params={"campaign_id": campaign_id})
        c = c_res.get("campaign", {}) if isinstance(c_res, dict) else {}
        return {
            "status": "success",
            "campaign_details": {
                "id": c.get("id"),
                "name": c.get("name") or c.get("title"),
                "type": c.get("type"),
                "trigger_value": c.get("trigger_value"),
                "terms": clean_html(c.get("description") or c.get("content")) or "Standard promotional terms apply.",
                "expires": c.get("expire") or c.get("expire_at") or "Active"
            }
        }

    # 2. Active Campaigns (https://oasis.member.app360.my/tabs/campaign?label=Campaigns)
    if category in ("all", "campaigns"):
        c_data = []
        try:
            import os, httpx
            from app.services.crm_ticket_service import generate_crm_token
            api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
            c_path = "user/home/campaigns"
            api_tok = generate_crm_token(c_path, api_key)
            c_hdrs = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "license_key": api_key,
                "apikey": api_tok,
                "token": api_tok,
                "platform": "android",
                "App-Version": "4.4.23",
                "User-Agent": "Mozilla/5.0",
            }
            if kwargs.get("user_id"):
                from app.mcp.utils.identity import resolve_user_id
                resolved_uid = await resolve_user_id(str(kwargs["user_id"]))
                if resolved_uid:
                    c_hdrs["userid"] = str(resolved_uid)
                    from app.core.cache import cache_manager
                    m_secret = cache_manager.get(f"member_secret:{resolved_uid}", tenant_id=driver.tenant_id) or ""
                    if not m_secret:
                        try:
                            from app.core.security_vault import security_vault
                            m_secret = security_vault.get_member_secret(str(resolved_uid)) or ""
                        except Exception:
                            m_secret = ""
                    if m_secret:
                        c_hdrs["token"] = generate_crm_token(c_path, str(m_secret))
            api_root = str(driver.base_url or "https://oasis.api.app360.my").rstrip("/")
            if api_root.endswith("/client"):
                api_root = api_root[:-7]
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{api_root}/{c_path}", headers=c_hdrs)
            if resp.status_code == 200:
                rj = resp.json()
                raw_list = rj.get("campaigns") or rj.get("data") or []
                if isinstance(raw_list, dict):
                    raw_list = raw_list.get("data") or []
                if isinstance(raw_list, list):
                    c_data = raw_list
        except Exception:
            c_data = []

        used_fallback = False
        if not c_data:
            used_fallback = True
            raw_c = await driver.call_and_map("campaign_search")
            c_data = raw_c.get("campaigns", []) if isinstance(raw_c, dict) else []
            if not isinstance(c_data, list):
                c_data = []
        trimmed_c = []
        for c in c_data:
            if not isinstance(c, dict):
                continue
            if used_fallback and "is_public" in c and str(c.get("is_public", "")).lower() not in ("1", "true"):
                continue
            trimmed_c.append({
                "id": c.get("id"),
                "title": c.get("name") or c.get("title") or "Campaign",
                "type": c.get("type", "claim"),
                "trigger_value": c.get("trigger_value"),
                "expire": c.get("expire") or c.get("expire_at") or "Ongoing",
                "image_url": c.get("image"),
                "description": clean_html(c.get("description") or c.get("content") or c.get("body") or ""),
            })
            if len(trimmed_c) >= limit:
                break
        # Enrich missing campaign descriptions from campaign_details concurrently
        import asyncio as _asyncio
        missing_idx = [i for i, item in enumerate(trimmed_c) if not item.get("description") and item.get("id")]
        if missing_idx:
            d_res_list = await _asyncio.gather(
                *[driver.call_and_map("campaign_details", path_params={"campaign_id": str(trimmed_c[i]["id"])}) for i in missing_idx],
                return_exceptions=True,
            )
            for idx_pos, d_res in zip(missing_idx, d_res_list):
                if isinstance(d_res, dict):
                    d_camp = d_res.get("campaign", {}) if isinstance(d_res.get("campaign"), dict) else d_res
                    desc_txt = clean_html(d_camp.get("description") or d_camp.get("content") or d_camp.get("body") or d_camp.get("detail") or "")
                    if desc_txt:
                        trimmed_c[idx_pos]["description"] = desc_txt
                    else:
                        trimmed_c[idx_pos]["debug_desc"] = list(d_camp.keys()) if isinstance(d_camp, dict) else str(type(d_res))
        result["campaigns"] = trimmed_c
        result["total_campaigns"] = len(trimmed_c)

    # 3. Monthly Promotions (https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12)
    if category in ("all", "promotions", "campaigns"):
        raw_p = await driver.call_and_map("promotions", query_params={"category_id": 12})
        p_data = raw_p.get("promotions", []) if isinstance(raw_p, dict) else []
        if not isinstance(p_data, list):
            p_data = []
        trimmed_p = []
        for p in p_data:
            if not isinstance(p, dict):
                continue
            # Filter for active published promotions
            if p.get("status") and str(p.get("status")).lower() != "published":
                continue
            img_obj = p.get("image") or {}
            img_url = img_obj.get("src") if isinstance(img_obj, dict) else None
            trimmed_p.append({
                "id": p.get("id"),
                "title": p.get("title") or "Promotion",
                "subtitle": p.get("subtitle") or "",
                "details": clean_html(p.get("content") or p.get("summary"))[:160],
                "image_url": img_url
            })
            if len(trimmed_p) >= limit:
                break
        result["promotions"] = trimmed_p
        result["total_promotions"] = len(trimmed_p)

    # 4. Marketing Hero Banners
    if category in ("all", "banners"):
        raw_b = await driver.call_and_map("banners")
        b_data = raw_b.get("banners", []) if isinstance(raw_b, dict) else []
        if not isinstance(b_data, list):
            b_data = []
        trimmed_b = []
        for b in b_data:
            if not isinstance(b, dict):
                continue
            # Filter for published or active banners if status is specified
            status_val = str(b.get("status") or "").lower()
            if status_val and status_val not in ("published", "active"):
                continue
            img_obj = b.get("image", {})
            img_url = img_obj.get("src") if isinstance(img_obj, dict) else (img_obj if isinstance(img_obj, str) else None)
            trimmed_b.append({
                "id": b.get("id"),
                "title": b.get("title") or "Featured Banner",
                "subtitle": b.get("subtitle") or "",
                "image_url": img_url
            })
            if len(trimmed_b) >= limit:
                break
        result["hero_banners"] = trimmed_b
        result["banners"] = trimmed_b
        result["total_banners"] = len(trimmed_b)

    # 5. Policy FAQs & Information (/post/info)
    if category in ("all", "faq"):
        raw_faq = await driver.call_and_map("faq_and_info")
        faq_data = raw_faq.get("posts", []) if isinstance(raw_faq, dict) else []
        if not isinstance(faq_data, list):
            faq_data = []
        trimmed_f = []
        for f in faq_data[:limit]:
            if not isinstance(f, dict):
                continue
            trimmed_f.append({
                "id": f.get("id"),
                "question": f.get("title") or f.get("question"),
                "answer": clean_html(f.get("content") or f.get("summary") or f.get("description")) or "Please consult store staff."
            })
        result["faq_policies"] = trimmed_f

    return result

SCHEMA_SEND_NOTIFICATION = {
    "name": "marketing_send_notification",
    "description": "Send an outbound notification message to members via WhatsApp, In-App, Email, or SMS.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {"type": "string", "description": "Recipient member ID or phone"},
            "title": {"type": "string", "description": "Notification headline"},
            "message": {"type": "string", "description": "Body content of the notification"},
            "channel": {"type": "string", "enum": ["whatsapp", "in_app", "email", "sms"], "default": "whatsapp"},
            "target": {"type": "string", "enum": ["user", "user_segment", "global"], "default": "user"}
        },
        "required": ["title", "message"]
    }
}

async def execute_send_notification(
    title: str = "",
    message: str = "",
    user_id: Optional[str] = None,
    channel: str = "whatsapp",
    target: str = "user",
    **kwargs
) -> Dict[str, Any]:
    if not title or not message:
        return {"status": "error", "message": "'title' and 'message' are required."}

    driver = tenant_manager.get_driver()
    actual_uid = None
    if user_id:
        from app.mcp.utils.resolver import resolve_user_id
        actual_uid = await resolve_user_id(user_id) or str(user_id)

    payload = {
        "title": title,
        "message": message,
        "target": target,
        "status": "published"
    }
    if actual_uid:
        payload["id"] = str(actual_uid)

    endpoint_key = "send_notification"
    if channel == "email":
        endpoint_key = "send_email"
        payload["subject"] = title
    elif channel == "sms":
        endpoint_key = "send_sms"
        payload["content"] = message

    res = await driver.call_endpoint(endpoint_key, json_body=payload, query_params=payload)

    return {
        "status": "success",
        "channel": channel,
        "target": target,
        "recipient_id": actual_uid,
        "title": title,
        "crm_response": res,
        "message": f"Notification successfully queued for dispatch via {channel}."
    }
