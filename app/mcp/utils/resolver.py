"""
Universal Member Identifier Resolver.
Dynamically resolves arbitrary identifiers (numeric User ID, phone number, referral code)
to the canonical internal CRM member ID using the active CRM driver.
"""

import re
from typing import Optional
from app.core.cache import cache_manager
from app.services.tenant_manager import tenant_manager

_VALID_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_+.-]{1,64}$")


async def resolve_user_id(identifier: Optional[str], force_fresh: bool = False) -> Optional[str]:
    """
    Resolves member identifier (ID, mobile phone number, or referral code)
    using the active CRM driver's 'search_user' endpoint.
    
    If force_fresh is True (e.g. for Tier 3 actions: claim, burn, spend, profile change),
    any cached uid_map is bypassed and the identifier is verified directly against CRM.
    """
    if not identifier:
        return None

    cleaned = str(identifier).strip()
    if not cleaned or ".." in cleaned or not _VALID_IDENTIFIER_RE.match(cleaned):
        return None

    # If already a numeric user ID and NOT forcing fresh verification, return as-is
    if cleaned.isdigit() and len(cleaned) <= 6 and not force_fresh:
        return cleaned

    if not force_fresh:
        cached_uid = cache_manager.get(f"uid_map:{cleaned}")
        if cached_uid:
            return str(cached_uid)

    driver = tenant_manager.get_driver()
    try:
        mapped = await driver.call_and_map("search_user", query_params={"keyword": cleaned})
        users_list = mapped.get("users", [])
        if not isinstance(users_list, list):
            users_list = []

        for u in users_list:
            if not isinstance(u, dict):
                continue
            uid = str(u.get("id") or u.get("user_id") or "").strip()
            if not uid:
                continue
            if uid == cleaned:
                cache_manager.set(f"uid_map:{cleaned}", uid, ttl_seconds=300)
                return uid
            contact = str(u.get("contact") or u.get("phone") or u.get("mobile") or "")
            if contact and (contact.endswith(cleaned) or cleaned.endswith(contact)):
                cache_manager.set(f"uid_map:{cleaned}", uid, ttl_seconds=300)
                cache_manager.set(f"uid_map:{contact}", uid, ttl_seconds=300)
                return uid

            ref = str(u.get("referral_code") or u.get("referral") or "").upper()
            if ref and ref == cleaned.upper():
                cache_manager.set(f"uid_map:{cleaned}", uid, ttl_seconds=300)
                cache_manager.set(f"uid_map:{ref}", uid, ttl_seconds=300)
                return uid

    except Exception:
        pass

    return None
