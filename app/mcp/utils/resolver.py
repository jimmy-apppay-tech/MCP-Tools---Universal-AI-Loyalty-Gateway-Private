"""
Universal Member Identifier Resolver.
Dynamically resolves arbitrary identifiers (numeric User ID, phone number, referral code)
to the canonical internal CRM member ID using the active CRM driver.
"""

from typing import Optional
from app.services.tenant_manager import tenant_manager

async def resolve_user_id(identifier: Optional[str]) -> Optional[str]:
    """
    Resolves member identifier (ID, mobile phone number, or referral code)
    using the active CRM driver's 'search_user' endpoint.
    """
    if not identifier:
        return None

    cleaned = str(identifier).strip()
    # If already a numeric user ID, return as-is
    if cleaned.isdigit() and len(cleaned) <= 6:
        return cleaned

    driver = tenant_manager.get_driver()
    try:
        mapped = await driver.call_and_map("search_user", query_params={"keyword": cleaned})
        users_list = mapped.get("users", [])
        if not isinstance(users_list, list):
            users_list = []

        for u in users_list:
            if not isinstance(u, dict):
                continue
            contact = str(u.get("contact") or u.get("phone") or u.get("mobile") or "")
            if contact and (contact.endswith(cleaned) or cleaned.endswith(contact)):
                return str(u.get("id") or u.get("user_id"))
            
            ref = str(u.get("referral_code") or u.get("referral") or "").upper()
            if ref and ref == cleaned.upper():
                return str(u.get("id") or u.get("user_id"))

    except Exception:
        pass

    return None
