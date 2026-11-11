"""
Tool 7: Store & Outlets Domain
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
Provides directory, geolocation, operating hours, and live open status.
"""

import asyncio
import re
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
                "description": "Optional geographic filter (e.g. 'Selangor', 'Puchong', 'Subang')."
            },
            "keyword": {
                "type": "string",
                "description": "Optional keyword search against outlet title, address, or shopping mall name."
            }
        }
    }
}

async def fetch_dynamic_crm_outlets(driver) -> List[Dict[str, Any]]:
    """
    Fetch all active brand outlets dynamically from the CRM categories and category detail endpoints.
    Cached for 5 minutes (300s) to keep responses blazing fast (<5ms).
    """
    cache_key = "dynamic_crm_outlets_v1"
    cached = cache_manager.get(cache_key)
    if isinstance(cached, list) and cached:
        return cached

    outlets_list: List[Dict[str, Any]] = []

    try:
        # Step 1: Fetch outlet categories
        cat_res = await driver.call_and_map("outlet_categories")
        categories = cat_res.get("categories", []) if isinstance(cat_res, dict) else []

        if isinstance(categories, list) and categories:
            tasks = []
            for c in categories:
                if isinstance(c, dict) and "id" in c:
                    cid = c["id"]
                    tasks.append(driver.call_and_map("outlet_category_details", path_params={"category_id": cid}))

            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for res in results:
                    if isinstance(res, dict) and "outlets" in res:
                        raw_outs = res["outlets"]
                        if isinstance(raw_outs, list):
                            for o in raw_outs:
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

        # Always merge configured outlets from app360.yaml (e.g. Default Outlet or manually added branches)
        yaml_outlets = driver.get_setting("outlets", []) or []
        existing_ids = {o.get("outlet_id") for o in outlets_list}
        for yo in yaml_outlets:
            if yo.get("outlet_id") not in existing_ids:
                outlets_list.append(yo)

        if outlets_list:
            cache_manager.set(cache_key, outlets_list, ttl_seconds=300)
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
    outlets_url = driver.get_setting("outlets_page_url", "https://oasis.member.app360.my/tabs/outlet?label=Outlets")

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
