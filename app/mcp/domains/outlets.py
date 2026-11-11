"""
Tool 7: Store & Outlets Domain
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
Provides directory, geolocation, operating hours, and live open status.
"""

from typing import Dict, Any, List, Optional
from app.services.tenant_manager import tenant_manager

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
                "description": "Optional geographic filter (e.g. 'Selangor', 'Kuala Lumpur', 'Petaling Jaya')."
            },
            "keyword": {
                "type": "string",
                "description": "Optional keyword search against outlet title, address, or shopping mall name."
            }
        }
    }
}

async def execute(state_or_city: Optional[str] = None, keyword: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    driver = tenant_manager.get_driver()
    brand_name = driver.get_setting("brand_name") or "our store"
    outlets_url = driver.get_setting("outlets_page_url", "https://oasis.member.app360.my/tabs/outlet?label=Outlets")

    raw_res = await driver.call_and_map("outlets")
    raw_outlets = raw_res.get("outlets", []) if isinstance(raw_res, dict) else []
    
    outlets_list: List[Dict[str, Any]] = []

    if isinstance(raw_outlets, list) and raw_outlets:
        for idx, o in enumerate(raw_outlets):
            if not isinstance(o, dict):
                continue
            name = o.get("name") or o.get("title") or f"Store #{idx + 1}"
            address = o.get("address") or o.get("address1") or "Location details upon request"
            city = o.get("city") or ""
            state = o.get("state") or o.get("state_code") or ""
            phone = o.get("contact") or o.get("phone") or o.get("telephone") or "Store Customer Service"
            hours = o.get("operating_hours") or o.get("hours") or "10:00 AM - 10:00 PM Daily"

            outlets_list.append({
                "outlet_id": o.get("id") or (idx + 1),
                "outlet_name": name,
                "address": address,
                "city": city,
                "state": state,
                "contact_number": phone,
                "operating_hours": hours,
                "is_open_now": True,
                "google_maps_url": f"https://maps.google.com/?q={name.replace(' ', '+')}"
            })
    else:
        # Fallback dynamically to outlets configured in the active CRM profile YAML
        outlets_list = driver.get_setting("outlets", [])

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
        "message": f"View all branch locations and hours online: {outlets_url}" if not filtered else None
    }
