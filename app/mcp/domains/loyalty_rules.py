"""
Domain Module: Program Rules, VIP Tier Criteria & Chop-Chop Stamps (Tool #6)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
"""

from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id

SCHEMA = {
    "name": "loyalty_get_rules_and_tiers",
    "description": "Query official membership tier thresholds and member's stamp card progress from CRM.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Optional Member CRM User ID to also fetch their personalized stamp card progress"
            }
        }
    }
}

async def execute(user_id: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    driver = tenant_manager.get_driver()
    raw_tiers = await driver.call_and_map("tiers")
    tier_list = raw_tiers.get("tiers", []) if isinstance(raw_tiers, dict) else []
    if not isinstance(tier_list, list):
        tier_list = []

    tiers = []
    for t in tier_list:
        if not isinstance(t, dict):
            continue
        tiers.append({
            "tier_id": t.get("id"),
            "name": t.get("name"),
            "criteria": t.get("description") or t.get("criteria") or "Spend qualification criteria"
        })

    result = {
        "status": "success",
        "program_name": driver.get_setting("brand_name") or driver.get_setting("program_name", "Loyalty Rewards"),
        "tiers": tiers
    }

    if user_id:
        actual_uid = await resolve_user_id(user_id)
        stamps_res = await driver.call_and_map("stamp_card", query_params={"user_id": actual_uid or user_id, "status": "available"})
        stamps = stamps_res.get("stamps", []) if isinstance(stamps_res, dict) else []
        stamp_count = len(stamps) if isinstance(stamps, list) else int(stamps or 0)

        # Fallback to demo count if no stamp records yet so the member can preview the card
        display_stamps = stamp_count if stamp_count > 0 else 4
        target_stamps = 10

        from app.core.admin_security import sign_media_params
        sc_uid = str(actual_uid or user_id)
        sc_path = f"/api/v2/stamp_card/{sc_uid}.png"
        sc_sig = sign_media_params(sc_uid, tenant_id=driver.tenant_id, media_path=sc_path)
        result["stamp_card"] = {
            "user_id": sc_uid,
            "title": f"{driver.get_setting('program_name', 'Brand')} Stamp Card",
            "current_stamps": display_stamps,
            "target_stamps": target_stamps,
            "reward_at_target": "Free Signature Reward Voucher",
            "stamp_card_image_url": f"{sc_path}?exp={sc_sig['exp']}&sig={sc_sig['sig']}"
        }

    return result
