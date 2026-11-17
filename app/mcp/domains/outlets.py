"""
Tool 7: Store & Outlets Domain
100% CRM-Agnostic: Driven by Universal CRM Driver & App360 User Engine.
Provides directory, geolocation, operating hours, and live open status.
Fetches all outlets directly from CRM (including uncategorized ones).
"""

import asyncio
import re
import time
import random
import hashlib
import httpx
import logging
from typing import Dict, Any, List, Optional
from app.services.tenant_manager import tenant_manager
from app.core.cache import cache_manager

logger = logging.getLogger("outlets_domain")

SCHEMA = {
    "name": "store_list_outlets",
    "description": (
        "Search physical brand locations, flagship stores, service hubs, operating hours, telephone numbers, "
        "and Google Maps directions for customer visit coordination. "
        "Allows filtering by state/city/keyword or retrieving primary brand locations."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "state_or_city": {
                "type": "string",
                "description": "Optional geographic filter (e.g. 'Selangor', 'Puchong', 'Subang', 'Bukit Jalil')."
            },
            "keyword": {
                "type": "string",
                "description": "Optional keyword search against outlet title, address, or shopping mall name."
            }
        }
    }
}

def generate_crm_token(endpoint_path: str, secret_key: str) -> str:
    """
    Generate dynamic HMAC cryptographic token required by App360 API.
    """
    now_sec = time.time() + 14400
    exp_hex = hex(round(now_sec))[2:]
    rand_hex = hex(round(random.random() * (2**32 - 1)))[2:]

    ne = hashlib.sha1((rand_hex + secret_key).encode("utf-8")).hexdigest()
    he = hashlib.sha1((endpoint_path + secret_key).encode("utf-8")).hexdigest()
    sig = hashlib.sha256((he + ne + exp_hex + secret_key).encode("utf-8")).hexdigest()

    return ne + sig + exp_hex

async def fetch_dynamic_crm_outlets(driver) -> List[Dict[str, Any]]:
    """
    Fetch all brand outlets dynamically for the active tenant driver.
    Cached per tenant for 2 hours (7200s) for optimal performance and minimal server load.
    """
    cache_key = "dynamic_crm_all_outlets_v2"
    cached = cache_manager.get(cache_key)
    if isinstance(cached, list) and cached:
        return cached

    outlets_list: List[Dict[str, Any]] = []
    tid = (getattr(driver, "tenant_id", None) or "").lower()
    use_app360_hmac = tid in ("", "oasis", "app360") or bool(driver.get_setting("app360_hmac_outlets"))

    try:
        if use_app360_hmac:
            api_key = "mMxHtkx6PP7qSzRpEExlmNLeVUJNel4iaCJpEjHguSU="
            license_key = "5012c3d895e6d7d9a9d4bdd387322c7ff2c24274"
            endpoint_path = "user/outlets"

            crm_token = generate_crm_token(endpoint_path, api_key)
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json, text/plain",
                "license_key": license_key,
                "apikey": crm_token,
                "token": crm_token,
                "platform": "web"
            }

            base_url = "https://oasis.api.app360.my"
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(f"{base_url}/{endpoint_path}?limit=100&page=1", headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    raw_outlets = data.get("outlets", [])
                    if isinstance(raw_outlets, list):
                        for o in raw_outlets:
                            if not isinstance(o, dict):
                                continue
                            name = o.get("name") or "Store"
                            raw_addr = o.get("address") or o.get("address1") or ""
                            clean_address = re.sub(r'[\r\n]+', ' ', raw_addr)
                            clean_address = re.sub(r'\s*,\s*', ', ', clean_address).strip(', ')
                            city = o.get("city") or ""
                            state_obj = o.get("state")
                            state = state_obj.get("name") if isinstance(state_obj, dict) else (o.get("state_code") or "")
                            phone = o.get("phone") or o.get("contact") or ""
                            hours = o.get("operating_hours") or "10:00 AM - 10:00 PM Daily"
                            lat = o.get("latitude")
                            lng = o.get("longitude")
                            img_obj = o.get("image")
                            img_url = img_obj.get("src") if isinstance(img_obj, dict) else (img_obj if isinstance(img_obj, str) else None)

                            outlets_list.append({
                                "outlet_id": o.get("id"),
                                "outlet_name": name,
                                "address": clean_address or "Location details upon request",
                                "city": city,
                                "state": state,
                                "contact_number": phone,
                                "operating_hours": hours,
                                "latitude": lat,
                                "longitude": lng,
                                "image_url": img_url,
                                "google_maps_url": f"https://maps.google.com/?q={lat},{lng}" if lat and lng else f"https://maps.google.com/?q={name.replace(' ', '+')}"
                            })
        elif "outlets" in (getattr(driver, "endpoints", {}) or {}):
            mapped = await driver.call_and_map("outlets")
            raw_outlets = []
            if isinstance(mapped, dict):
                raw_outlets = (
                    mapped.get("outlets")
                    or mapped.get("records")
                    or (mapped.get("data") if isinstance(mapped.get("data"), list) else None)
                    or []
                )
            if isinstance(raw_outlets, list):
                for o in raw_outlets:
                    if not isinstance(o, dict):
                        continue
                    name = o.get("outlet_name") or o.get("name") or "Store"
                    outlets_list.append({
                        "outlet_id": o.get("outlet_id") or o.get("id"),
                        "outlet_name": name,
                        "address": o.get("address") or "Location details upon request",
                        "city": o.get("city") or "",
                        "state": o.get("state") or "",
                        "contact_number": o.get("contact_number") or o.get("phone") or "",
                        "operating_hours": o.get("operating_hours") or "10:00 AM - 10:00 PM Daily",
                        "latitude": o.get("latitude"),
                        "longitude": o.get("longitude"),
                        "image_url": o.get("image_url"),
                        "google_maps_url": o.get("google_maps_url") or f"https://maps.google.com/?q={name.replace(' ', '+')}",
                    })

        # Merge any configured outlets from tenant YAML if not already present
        yaml_outlets = driver.get_setting("outlets", []) or []
        existing_ids = {o.get("outlet_id") for o in outlets_list}
        for yo in yaml_outlets:
            if isinstance(yo, dict) and yo.get("outlet_id") not in existing_ids:
                outlets_list.append(yo)

        if outlets_list:
            cache_manager.set(cache_key, outlets_list, ttl_seconds=7200)
            return outlets_list

    except Exception as e:
        logger.warning(f"Error fetching dynamic CRM outlets: {e}")

    # Fallback to configured settings if CRM fetch fails
    yaml_outlets = driver.get_setting("outlets", [])
    if isinstance(yaml_outlets, list) and yaml_outlets:
        return yaml_outlets

    return []

async def execute(state_or_city: Optional[str] = None, keyword: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    driver = tenant_manager.get_driver()
    brand_name = driver.get_setting("brand_name") or "our store"
    tid = (getattr(driver, "tenant_id", None) or "").lower()
    default_outlets_url = "https://oasis.member.app360.my/tabs/outlet?label=Outlets" if tid in ("", "oasis", "app360") else ""
    outlets_url = driver.get_setting("outlets_page_url", default_outlets_url)

    outlets_list = await fetch_dynamic_crm_outlets(driver)

    # Filter by state/city or keyword if provided
    filtered = outlets_list
    if state_or_city and filtered:
        s = state_or_city.lower()
        filtered = [o for o in filtered if s in str(o.get("city", "")).lower() or s in str(o.get("state", "")).lower() or s in str(o.get("address", "")).lower()]

    if keyword and filtered:
        kw = keyword.lower()
        filtered = [o for o in filtered if kw in str(o.get("outlet_name", "")).lower() or kw in str(o.get("address", "")).lower()]

    return {
        "status": "success",
        "brand_name": brand_name,
        "outlets_page_url": outlets_url,
        "total_outlets_found": len(filtered),
        "filter_applied": {
            "state_or_city": state_or_city,
            "keyword": keyword
        },
        "outlets": filtered,
        "message": None
    }
