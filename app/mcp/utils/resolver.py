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
    100% LIVE against CRM 'search_user' endpoint with ZERO local memory caching.
    Ensures phone number changes, deletions, or edits in App360 reflect immediately.
    """
    if not identifier:
        return None

    cleaned = str(identifier).strip()
    if not cleaned or ".." in cleaned or not _VALID_IDENTIFIER_RE.match(cleaned):
        return None

    # If already a numeric CRM internal user ID (1 to 8 digits), it IS the canonical User ID!
    if cleaned.isdigit() and len(cleaned) <= 8:
        return cleaned

    driver = tenant_manager.get_driver()
    try:
        clean_digits = re.sub(r"\D", "", cleaned)
        search_payloads = []
        if clean_digits:
            search_payloads.append({"contact": cleaned})
            if clean_digits != cleaned:
                search_payloads.append({"contact": clean_digits})
            if clean_digits.startswith("60") and len(clean_digits) >= 11:
                search_payloads.append({"contact": "0" + clean_digits[2:]})
            elif clean_digits.startswith("0") and len(clean_digits) >= 10:
                search_payloads.append({"contact": "60" + clean_digits[1:]})
        search_payloads.append({"referral_code": cleaned})
        search_payloads.append({"keyword": cleaned})

        for payload in search_payloads:
            try:
                mapped = await driver.call_and_map("search_user", json_body=payload)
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
                        return uid

                    contact = str(u.get("contact") or u.get("phone") or u.get("mobile") or "")
                    clean_c = re.sub(r"\D", "", contact)

                    # Exact phone match only (handling country code 60 vs 0)
                    if clean_digits and clean_c and len(clean_digits) >= 8 and len(clean_c) >= 8:
                        cd_tail = clean_digits[2:] if clean_digits.startswith("60") else (clean_digits[1:] if clean_digits.startswith("0") else clean_digits)
                        cc_tail = clean_c[2:] if clean_c.startswith("60") else (clean_c[1:] if clean_c.startswith("0") else clean_c)
                        if cd_tail == cc_tail:
                            return uid

                    ref = str(u.get("referral_code") or u.get("referral") or "").upper()
                    if ref and ref == cleaned.upper():
                        return uid
            except Exception:
                continue

    except Exception:
        pass

    return None
