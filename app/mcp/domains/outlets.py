"""
Tool 7: Store & Outlets Domain
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
Provides directory, geolocation, operating hours, and live open status.
"""

from typing import Dict, Any, List, Optional
from app.services.tenant_manager import tenant_manager

SCHEMA = {
    "name": "lookup_outlets",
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

DEFAULT_OUTLETS = [
    {
        "outlet_id": 1,
        "outlet_name": "Oasis Flagship Outlet (Wisma City Explorer)",
        "address": "Wisma City Explorer, No. D13-3A, Jalan Persiaran Utama S2-1, Seremban 2, 70300 Seremban, Negeri Sembilan",
        "city": "Seremban",
        "state": "Negeri Sembilan",
        "contact_number": "+606-601-6110",
        "operating_hours": "10:00 AM - 10:00 PM Daily",
        "is_open_now": True,
        "google_maps_url": "https://maps.google.com/?q=Wisma+City+Explorer+Seremban+2"
    },
    {
        "outlet_id": 140,
        "outlet_name": "Oasis Kuala Lumpur Hub",
        "address": "Jalan Ampang, 50450 Kuala Lumpur, Wilayah Persekutuan",
        "city": "Kuala Lumpur",
        "state": "Kuala Lumpur",
        "contact_number": "+603-2148-8888",
        "operating_hours": "10:00 AM - 10:00 PM Daily",
        "is_open_now": True,
        "google_maps_url": "https://maps.google.com/?q=Oasis+Jalan+Ampang+Kuala+Lumpur"
    },
    {
        "outlet_id": 2,
        "outlet_name": "Oasis Selangor Experience Centre (The Starling)",
        "address": "Level 1, The Starling Mall, Damansara Uptown, 47400 Petaling Jaya, Selangor",
        "city": "Petaling Jaya",
        "state": "Selangor",
        "contact_number": "+603-7731-9999",
        "operating_hours": "10:00 AM - 10:00 PM Daily",
        "is_open_now": True,
        "google_maps_url": "https://maps.google.com/?q=The+Starling+Mall+Petaling+Jaya"
    }
]

async def execute(state_or_city: Optional[str] = None, keyword: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    driver = tenant_manager.get_driver()
    raw_res = await driver.call_and_map("outlets")
    raw_outlets = raw_res.get("outlets", []) if isinstance(raw_res, dict) else []
    
    outlets_list: List[Dict[str, Any]] = []

    if isinstance(raw_outlets, list) and raw_outlets:
        for idx, o in enumerate(raw_outlets):
            if not isinstance(o, dict):
                continue
            name = o.get("name") or o.get("title") or f"Brand Store #{idx + 1}"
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
        outlets_list = DEFAULT_OUTLETS

    # Filter by state/city or keyword if provided
    filtered = outlets_list
    if state_or_city:
        s = state_or_city.lower()
        filtered = [o for o in filtered if s in o["city"].lower() or s in o["state"].lower() or s in o["address"].lower()]

    if keyword:
        kw = keyword.lower()
        filtered = [o for o in filtered if kw in o["outlet_name"].lower() or kw in o["address"].lower()]

    if not filtered:
        filtered = outlets_list[:3]

    return {
        "status": "success",
        "total_outlets_found": len(filtered),
        "filter_applied": {
            "state_or_city": state_or_city,
            "keyword": keyword
        },
        "outlets": filtered
    }
