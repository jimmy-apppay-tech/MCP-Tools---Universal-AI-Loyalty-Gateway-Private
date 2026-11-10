"""
Domain Module: Marketing Offers, Live Hero Banners & Policy FAQs (Tool #5)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
"""

from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager

SCHEMA = {
    "name": "marketing_get_promos_and_faq",
    "description": "Public Discovery tool. Fetches active promotional dining campaigns, live marketing hero banners, deal categories, and customer support policy FAQs.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": "Content category: 'all', 'campaigns', 'banners', 'deals', or 'faq'",
                "enum": ["all", "campaigns", "banners", "deals", "faq"],
                "default": "all"
            },
            "campaign_id": {
                "type": "string",
                "description": "Optional specific campaign ID to inspect detailed T&C and rules"
            },
            "limit": {
                "type": "integer",
                "description": "Maximum records to return",
                "default": 3
            }
        }
    }
}

async def execute(category: str = "all", campaign_id: Optional[str] = None, limit: int = 3, **kwargs) -> Dict[str, Any]:
    driver = tenant_manager.get_driver()
    result = {"status": "success", "category_filter": category}

    # Inspect specific campaign details if requested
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
                "terms": c.get("description") or c.get("content") or "Standard promotional terms apply.",
                "expires": c.get("expire") or c.get("expire_at") or "Active"
            }
        }

    # Active Campaigns
    if category in ("all", "campaigns"):
        raw_c = await driver.call_and_map("campaign_search")
        c_data = raw_c.get("campaigns", []) if isinstance(raw_c, dict) else []
        if not isinstance(c_data, list):
            c_data = []
        trimmed_c = []
        for c in c_data[:limit]:
            if not isinstance(c, dict):
                continue
            trimmed_c.append({
                "id": c.get("id"),
                "name": c.get("name") or c.get("title"),
                "type": c.get("type", "claim"),
                "expire": c.get("expire") or c.get("expire_at") or "Active"
            })
        result["campaigns"] = trimmed_c

    # Marketing Hero Banners
    if category in ("all", "banners"):
        raw_b = await driver.call_and_map("banners")
        b_data = raw_b.get("banners", []) if isinstance(raw_b, dict) else []
        if not isinstance(b_data, list):
            b_data = []
        trimmed_b = []
        for b in b_data[:limit]:
            if not isinstance(b, dict):
                continue
            img_obj = b.get("image", {})
            img_url = img_obj.get("src") if isinstance(img_obj, dict) else None
            trimmed_b.append({
                "id": b.get("id"),
                "title": b.get("title"),
                "subtitle": b.get("subtitle") or "",
                "image_url": img_url
            })
        result["hero_banners"] = trimmed_b

    # Deal Categories
    if category in ("all", "deals"):
        raw_cat = await driver.call_and_map("categories")
        cat_data = raw_cat.get("categories", []) if isinstance(raw_cat, dict) else []
        if not isinstance(cat_data, list):
            cat_data = []
        result["deal_categories"] = [
            {"id": cat.get("id"), "name": cat.get("name")}
            for cat in cat_data[:5] if isinstance(cat, dict)
        ]

    # Policy FAQs & Information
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
                "answer": f.get("summary") or f.get("description") or f.get("answer") or "Please consult store staff."
            })
        result["faq_policies"] = trimmed_f

    return result


SCHEMA_SEND_NOTIFICATION = {
    "name": "marketing_send_notification",
    "description": (
        "Send an outbound broadcast or personalized notification message to members via "
        "WhatsApp, In-App notification, Email, or SMS."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Recipient member ID or phone number (not required if target is 'global')"
            },
            "title": {
                "type": "string",
                "description": "Notification headline or subject"
            },
            "message": {
                "type": "string",
                "description": "Body content of the notification message"
            },
            "channel": {
                "type": "string",
                "enum": ["whatsapp", "in_app", "email", "sms"],
                "default": "whatsapp",
                "description": "Messaging channel to dispatch through"
            },
            "target": {
                "type": "string",
                "enum": ["user", "user_segment", "global"],
                "default": "user",
                "description": "Recipient target scope ('user', 'user_segment', or 'global')"
            }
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
    """Dispatch outbound notification or broadcast to member(s)."""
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
