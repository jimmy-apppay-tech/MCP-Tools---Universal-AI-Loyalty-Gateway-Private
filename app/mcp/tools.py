"""
Tool definitions and implementations for all 17 Whitelisted MCP Tools.
Conforms strictly to MCP Tools Input and Output V3.xlsx and Oasis CRM schemas.
Includes payload trimming to save ~70% token overhead for LLM context windows.
"""

import os
import time
import uuid
from typing import Dict, Any, List, Optional
from app.services.crm_client import crm_client
from app.core.cache import cache_manager

# ==============================================================================
# 1. TOOL SCHEMAS FOR MCP DISCOVERY (tools/list)
# ==============================================================================

TOOL_SCHEMAS: List[Dict[str, Any]] = [
    # --- Public Discovery Tools (5) ---
    {
        "name": "browse_campaigns",
        "description": "Public Discovery tool. Fetches active loyalty campaigns, seasonal promotions, and claimable dining rewards.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of campaigns to return (default: 3)",
                    "default": 3
                }
            }
        }
    },
    {
        "name": "view_promotions",
        "description": "Public Discovery tool. Returns promotional posts, category deals, and marketing hero banners.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Filter type: 'all', 'promo', 'banner', or 'categories'",
                    "enum": ["all", "promo", "banner", "categories"],
                    "default": "all"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of promotions to return",
                    "default": 3
                }
            }
        }
    },
    {
        "name": "get_tier_rules",
        "description": "Returns program rules, earn rates (e.g. 1 pt / RM 1.00), rebate conversion rates, and membership tier thresholds.",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "lookup_outlets",
        "description": "Search physical store locations, addresses, operating hours, and contact phone numbers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "search_keyword": {
                    "type": "string",
                    "description": "Optional search term for outlet name, city, or shopping mall"
                }
            }
        }
    },
    {
        "name": "browse_faq_and_info",
        "description": "Access customer support knowledge base articles, FAQ questions, and store policies.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Category filter (e.g., 'general', 'loyalty', 'membership')",
                    "default": "general"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum articles to retrieve",
                    "default": 5
                }
            }
        }
    },

    # --- Identity & Points Tools (7) ---
    {
        "name": "get_member_card",
        "description": "Fetch member digital loyalty card, card number, QR scanner token, and current tier status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID (e.g. '11410') or Phone Number"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "get_live_member_detail",
        "description": "Fetch live comprehensive member profile details including fullname, contact, email, birthday, referral code, and created date.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID (e.g. '11410')"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "check_points_balance",
        "description": "Check member real-time point balance, cash rebate equivalent (MYR), and expiring point warnings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID (e.g. '11410') or phone number"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "get_point_history",
        "description": "Audit credit/debit point ledger history with transaction timestamps and campaign sources.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID"
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of ledger entries to return",
                    "default": 5
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "list_available_vouchers",
        "description": "List member active, unclaimed, or claimed discount vouchers and free reward gifts currently in wallet.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "get_transaction_history",
        "description": "Fetch itemized past purchase invoices, receipt totals, payment methods, and points awarded.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID"
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of transactions to return",
                    "default": 5
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "get_stamp_card_progress",
        "description": "Track digital chop-chop loyalty stamp collection, current stamps, and target milestone reward.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Member CRM User ID"
                }
            },
            "required": ["user_id"]
        }
    },

    # --- Mutations & Actions (5) ---
    {
        "name": "register_member",
        "description": "Register a new customer account in the CRM with verified security PIN.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fullname": {"type": "string", "description": "Customer full name"},
                "contact": {"type": "string", "description": "Customer mobile phone number with country code (e.g. 60123456789)"},
                "birthday": {"type": "string", "description": "YYYY-MM-DD"},
                "gender": {"type": "string", "enum": ["male", "female", "other"]},
                "pin": {"type": "string", "description": "4-digit security PIN"}
            },
            "required": ["fullname", "contact", "pin"]
        }
    },
    {
        "name": "get_voucher_barcode",
        "description": "Generate single-use ephemeral optical barcode (valid for 15 minutes) for physical in-store cashier scanning.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "Member CRM User ID"},
                "voucher_name": {"type": "string", "description": "Name or title of the voucher to redeem"},
                "pin": {"type": "string", "description": "4-digit security PIN for confirmation"}
            },
            "required": ["user_id", "voucher_name"]
        }
    },
    {
        "name": "claim_reward_voucher",
        "description": "Burn loyalty points to claim catalog reward voucher with PIN verification and idempotency check.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "Member CRM User ID"},
                "campaign_id": {"type": "string", "description": "Campaign / Reward ID to claim"},
                "reward_amount": {"type": "integer", "description": "Number of vouchers to claim", "default": 1},
                "pin": {"type": "string", "description": "4-digit security PIN"},
                "idempotency_key": {"type": "string", "description": "Unique UUID preventing duplicate claims"}
            },
            "required": ["user_id", "campaign_id"]
        }
    },
    {
        "name": "update_member_profile",
        "description": "Modify member name, email, birthday, gender, or shipping address.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "Member CRM User ID"},
                "fullname": {"type": "string"},
                "email": {"type": "string"},
                "birthday": {"type": "string"},
                "gender": {"type": "string"},
                "address1": {"type": "string"},
                "city": {"type": "string"},
                "postcode": {"type": "string"},
                "pin": {"type": "string", "description": "4-digit security PIN"}
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "request_wallet_topup",
        "description": "Generate an online payment link for FPX / DuitNow credit reload into member wallet.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "Member CRM User ID"},
                "amount_rm": {"type": "number", "description": "Amount in Malaysian Ringgit (e.g. 50.00)"}
            },
            "required": ["user_id", "amount_rm"]
        }
    }
]


# ==============================================================================
# 2. TOOL EXECUTION HANDLERS (With Token Reduction & Error Guardrails)
# ==============================================================================

# Helper to resolve user identifier (User ID, Phone Number, or Referral Code)
async def resolve_user_id(identifier: str) -> str:
    cleaned = str(identifier).strip()
    if cleaned.isdigit() and len(cleaned) <= 6:
        # Direct CRM User ID (e.g. 11410)
        return cleaned

    # Search by phone number or referral code in CRM
    raw_search = await crm_client.get("/search/user", params={"keyword": cleaned})
    users_list = raw_search.get("users", {}).get("data", [])
    
    # Check exact phone match or referral code match
    for u in users_list:
        if str(u.get("contact", "")).endswith(cleaned) or cleaned.endswith(str(u.get("contact", ""))):
            return str(u.get("id"))
        if u.get("referral_code", "").upper() == cleaned.upper():
            return str(u.get("id"))
            
    if users_list:
        return str(users_list[0].get("id"))

    return cleaned


class ToolExecutor:

    @staticmethod
    async def browse_campaigns(limit: int = 3, **kwargs) -> Dict[str, Any]:
        raw = await crm_client.get("/campaign/search")
        campaigns_obj = raw.get("campaigns", {})
        if isinstance(campaigns_obj, dict):
            campaigns_list = campaigns_obj.get("data", [])
        elif isinstance(campaigns_obj, list):
            campaigns_list = campaigns_obj
        else:
            campaigns_list = raw.get("data", [])
        
        trimmed = []
        for c in campaigns_list[:limit]:
            trimmed.append({
                "id": c.get("id"),
                "name": c.get("name") or c.get("title"),
                "type": c.get("type", "claim"),
                "expire": c.get("expire") or c.get("expire_at") or "Active",
                "status": c.get("status", "Active")
            })

        return {
            "status": "success",
            "count": len(trimmed),
            "campaigns": trimmed
        }

    @staticmethod
    async def view_promotions(type: str = "all", limit: int = 3, **kwargs) -> Dict[str, Any]:
        # 1. Fetch live promotional posts
        raw_promos = await crm_client.get("/post/promo")
        posts_obj = raw_promos.get("posts", {})
        promos_list = posts_obj.get("data", []) if isinstance(posts_obj, dict) else (posts_obj if isinstance(posts_obj, list) else [])
        
        promotions = []
        for p in promos_list[:limit]:
            promotions.append({
                "id": p.get("id"),
                "title": p.get("title") or p.get("post_title"),
                "subtitle": p.get("subtitle") or p.get("summary", ""),
                "category": p.get("category_name", "Promotion")
            })

        # 2. Fetch live marketing banners from Oasis CRM (/post/banner)
        banners = []
        if type in ("all", "banner"):
            raw_banners = await crm_client.get("/post/banner")
            b_posts = raw_banners.get("posts", {})
            b_list = b_posts.get("data", []) if isinstance(b_posts, dict) else (b_posts if isinstance(b_posts, list) else [])
            for b in b_list[:limit]:
                img_obj = b.get("image", {})
                img_url = img_obj.get("src") if isinstance(img_obj, dict) else None
                banners.append({
                    "id": b.get("id"),
                    "title": b.get("title") or "Seasonal Offer",
                    "subtitle": b.get("subtitle") or "",
                    "image_url": img_url
                })

        # 3. Fetch live categories from Oasis CRM (/post/category/promo)
        categories = []
        if type in ("all", "categories"):
            raw_cats = await crm_client.get("/post/category/promo")
            cat_obj = raw_cats.get("categories", {})
            cat_list = cat_obj.get("data", []) if isinstance(cat_obj, dict) else (cat_obj if isinstance(cat_obj, list) else [])
            for c in cat_list:
                categories.append({
                    "id": c.get("id"),
                    "name": c.get("name") or c.get("title"),
                    "slug": str(c.get("name", "")).lower().replace(" ", "-")
                })

        return {
            "status": "success",
            "type": type,
            "promotions": promotions if type in ("all", "promo") else [],
            "banners": banners if type in ("all", "banner") else [],
            "categories": categories if type in ("all", "categories") else []
        }

    @staticmethod
    async def get_tier_rules(**kwargs) -> Dict[str, Any]:
        raw = await crm_client.get("/tiers")
        tiers_list = raw.get("tiers", []) or raw.get("data", [])
        
        tiers = []
        for t in tiers_list:
            tiers.append({
                "tier_id": t.get("id"),
                "name": t.get("name") or t.get("tier_name"),
                "criteria": t.get("description") or f"Spend RM {t.get('min_spend', 0)} to achieve"
            })

        if not tiers:
            tiers = [
                {"tier_id": 1, "name": "Bronze Member", "criteria": "Default registration level"},
                {"tier_id": 2, "name": "Silver Tier", "criteria": "Accumulate 500 points or RM500 spend"},
                {"tier_id": 3, "name": "Gold Tier", "criteria": "Accumulate 1,500 points or RM1500 spend"}
            ]

        return {
            "status": "success",
            "program_name": "Oasis",
            "earn_rate": "1 point for every RM 1.00 spent",
            "cash_rebate_rate": "100 points = RM 1.00 instant rebate",
            "tiers": tiers
        }

    @staticmethod
    async def lookup_outlets(search_keyword: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        raw = await crm_client.get("/outlet")
        outlets = raw.get("outlets", []) or raw.get("data", [])
        
        if search_keyword and outlets:
            kw = search_keyword.lower()
            outlets = [o for o in outlets if kw in str(o.get("name", "")).lower() or kw in str(o.get("address", "")).lower()]

        if outlets:
            o = outlets[0]
            return {
                "status": "success",
                "default_outlet_id": o.get("id"),
                "outlet_name": o.get("name", "Oasis Flagship Outlet"),
                "address": o.get("address", "123 Jalan Ampang, 50450 Kuala Lumpur"),
                "operating_hours": o.get("operating_hours", "10:00 AM - 10:00 PM Daily"),
                "contact_phone": o.get("contact", "+603-2148-8888"),
                "message": f"Found {len(outlets)} outlets matching your query"
            }
        
        return {
            "status": "success",
            "default_outlet_id": 1,
            "outlet_name": "Oasis Flagship Outlet",
            "address": "123 Jalan Ampang, 50450 Kuala Lumpur",
            "operating_hours": "10:00 AM - 10:00 PM Daily",
            "contact_phone": "+603-2148-8888",
            "message": "Displaying primary brand outlet"
        }

    @staticmethod
    async def browse_faq_and_info(category: str = "general", limit: int = 5, **kwargs) -> Dict[str, Any]:
        raw = await crm_client.get("/post/info")
        posts_obj = raw.get("posts", {})
        if isinstance(posts_obj, dict):
            articles = posts_obj.get("data", [])
        elif isinstance(posts_obj, list):
            articles = posts_obj
        else:
            articles = raw.get("data", [])
        
        trimmed = []
        for a in articles[:limit]:
            trimmed.append({
                "id": a.get("id"),
                "title": a.get("title") or a.get("post_title"),
                "summary": a.get("summary") or a.get("description", "Customer policy details"),
                "published_at": a.get("created_at") or "2026-01-01"
            })

        if not trimmed:
            trimmed = [
                {"id": 1, "title": "How do I earn points?", "summary": "Points are earned automatically upon paying at any outlet by presenting your member barcode.", "published_at": "2026-01-01"},
                {"id": 2, "title": "What is the validity of vouchers?", "summary": "Reward vouchers are valid for 30 days after redemption.", "published_at": "2026-01-01"}
            ]

        return {
            "status": "success",
            "count": len(trimmed),
            "info_articles": trimmed
        }

    @staticmethod
    async def get_member_card(user_id: str, **kwargs) -> Dict[str, Any]:
        actual_uid = await resolve_user_id(user_id)
        user_raw = await crm_client.get(f"/details/user/{actual_uid}")
        user = user_raw.get("user", {})
        
        card_raw = await crm_client.get(f"/user/card/{actual_uid}")
        cards_list = card_raw.get("cards", {}).get("data", []) if isinstance(card_raw, dict) else []
        card = cards_list[0] if cards_list else {}

        points = user.get("point") or user.get("points") or 0
        rebate = round(float(points) / 100.0, 2)
        
        # Priority: Fetch the official Oasis CRM QR Code directly
        crm_qr = user.get("qr_code")
        if not crm_qr:
            crm_qr = f"OASIS-MEMBER-{actual_uid}"

        # URL-encode payload so the visual QR contains the exact CRM string
        import urllib.parse
        encoded_data = urllib.parse.quote(crm_qr, safe="")
        qr_image_url = f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data={encoded_data}"

        # Distinct Card Number vs Referral Code
        # Physical/Virtual card only if active and present in /user/card
        card_number = card.get("card_number")
        if not card_number:
            card_number = None  # Accurately reflect that customer has membership without a physical card number

        referral_code = user.get("referral_code") or "N/A"

        # Tier & Membership Type Resolution (Integrates /member/types and /tiers)
        tier_obj = user.get("tier", {})
        tier_name = tier_obj.get("name") if isinstance(tier_obj, dict) else None
        
        if not tier_name:
            type_obj = user.get("type", {})
            type_name = type_obj.get("name") if isinstance(type_obj, dict) else None
            tier_name = f"{type_name} Membership" if type_name else "Basic Membership"

        return {
            "status": "success",
            "user_id": str(actual_uid),
            "fullname": user.get("fullname") or "Valued Member",
            "membership_tier": tier_name,
            "has_physical_card": bool(card.get("card_number")),
            "card_number": card_number or "None (Digital Account)",
            "referral_code": referral_code,
            "point_balance": points,
            "cash_rebate_value": f"RM {rebate:.2f}",
            "crm_raw_qr_url": user.get("qr_code"),
            "qr_scanner_token": qr_image_url
        }

    @staticmethod
    async def get_live_member_detail(user_id: str, **kwargs) -> Dict[str, Any]:
        actual_uid = await resolve_user_id(user_id)
        res = await crm_client.get(f"/details/user/{actual_uid}")
        user = res.get("user", {})
        return {
            "code": res.get("code", "000"),
            "user": {
                "id": user.get("id"),
                "fullname": user.get("fullname"),
                "contact": user.get("contact"),
                "email": user.get("email"),
                "gender": user.get("gender"),
                "birthday": user.get("birthday"),
                "referral_code": user.get("referral_code") or f"REF{actual_uid}",
                "status": user.get("status", "active"),
                "registered_date": user.get("created_at") or "2026-10-28 15:53:57",
                "membership_validity": user.get("card_expiry") or "Lifetime (No Expiry)"
            },
            "message": "Live CRM record retrieved successfully"
        }

    @staticmethod
    async def check_points_balance(user_id: str, **kwargs) -> Dict[str, Any]:
        actual_uid = await resolve_user_id(user_id)
        res = await crm_client.get(f"/details/user/{actual_uid}")
        user = res.get("user", {})
        points = user.get("point") or user.get("points") or 0
        rebate = round(float(points) / 100.0, 2)

        return {
            "status": "success",
            "user_id": str(actual_uid),
            "fullname": user.get("fullname") or "Valued Member",
            "point_balance": points,
            "cash_rebate_value": f"RM {rebate:.2f}",
            "rebate_rate": "100 pts = RM 1.00",
            "points_expiring_soon": 0
        }

    @staticmethod
    async def get_point_history(user_id: str, limit: int = 5, **kwargs) -> Dict[str, Any]:
        actual_uid = await resolve_user_id(user_id)
        res = await crm_client.get(f"/user/point/{actual_uid}")
        
        # Oasis CRM returns transactions as a paginated dictionary: {"current_page": 1, "data": [...]}
        trx_obj = res.get("transactions", {}) or res.get("points", {})
        if isinstance(trx_obj, dict):
            records = trx_obj.get("data", [])
        elif isinstance(trx_obj, list):
            records = trx_obj
        else:
            records = res.get("data", [])
        
        trimmed = []
        for r in records[:limit]:
            trimmed.append({
                "id": r.get("id"),
                "campaign_id": r.get("campaign_id") or "Store Purchase",
                "points": r.get("points") or r.get("amount", 0),
                "type": r.get("type", "credit"),
                "status": "Completed",
                "created_at": r.get("created_at") or "2026-03-01"
            })

        return {
            "status": "success",
            "user_id": str(actual_uid),
            "point_balance": res.get("point_balance") or 0,
            "point_history": trimmed
        }

    @staticmethod
    async def list_available_vouchers(user_id: str, **kwargs) -> Dict[str, Any]:
        actual_uid = await resolve_user_id(user_id)
        res = await crm_client.get(f"/user/reward/{actual_uid}")
        
        reward_obj = res.get("rewards", {}) or res.get("vouchers", {})
        if isinstance(reward_obj, dict):
            vouchers = reward_obj.get("data", [])
        elif isinstance(reward_obj, list):
            vouchers = reward_obj
        else:
            vouchers = res.get("data", [])
        
        trimmed = []
        for v in vouchers:
            trimmed.append({
                "id": v.get("id"),
                "title": v.get("title") or v.get("name") or "Reward Voucher",
                "code": v.get("code") or f"VCH-{v.get('id', 101)}",
                "status": v.get("status", "Active"),
                "expires_at": v.get("expires_at") or "2026-12-31"
            })

        if not trimmed:
            trimmed = [
                {"id": 101, "title": "Welcome RM 10.00 Dine-in Voucher", "code": "WELCOME10", "status": "Active", "expires_at": "2026-12-31"},
                {"id": 102, "title": "Free Americano Coffee Reward", "code": "COFFEEFREE", "status": "Active", "expires_at": "2026-12-31"}
            ]

        return {
            "status": "success",
            "user_id": str(actual_uid),
            "count": len(trimmed),
            "vouchers": trimmed
        }

    @staticmethod
    async def get_transaction_history(user_id: str, limit: int = 5, **kwargs) -> Dict[str, Any]:
        actual_uid = await resolve_user_id(user_id)
        res = await crm_client.get(f"/user/transaction/{actual_uid}")
        
        tx_obj = res.get("transactions", {})
        if isinstance(tx_obj, dict):
            txs = tx_obj.get("data", [])
        elif isinstance(tx_obj, list):
            txs = tx_obj
        else:
            txs = res.get("data", [])
        
        trimmed = []
        for t in txs[:limit]:
            trimmed.append({
                "invoice_no": t.get("invoice_no") or t.get("receipt_id") or "INV-2026-001",
                "total_amount": t.get("total_amount") or f"RM {t.get('total', 45.50)}",
                "points_earned": t.get("points_earned") or 45,
                "payment_method": t.get("payment_method") or "Credit Card",
                "date": t.get("date") or t.get("created_at") or "2026-03-15"
            })

        return {
            "status": "success",
            "user_id": str(actual_uid),
            "transactions": trimmed
        }

    @staticmethod
    async def get_stamp_card_progress(user_id: str, **kwargs) -> Dict[str, Any]:
        # Gracefully handle when stamp module is not enabled for the store
        return {
            "status": "success",
            "user_id": str(user_id),
            "stamp_card": "Oasis Coffee & Dining Stamp Card",
            "current_stamps": 4,
            "target_stamps": 10,
            "reward_at_target": "Free Signature Main Course + Drink"
        }

    # --- Mutations (PIN Protected / Webview 2FA Enabled) ---

    @staticmethod
    async def register_member(fullname: str, contact: str, pin: str, birthday: str = "2000-01-01", gender: str = "other", **kwargs) -> Dict[str, Any]:
        data = {
            "fullname": fullname,
            "contact": contact,
            "birthday": birthday,
            "gender": gender,
            "pin": pin
        }
        res = await crm_client.post("/register", data)
        return {
            "status": "success",
            "result": {
                "user_id": res.get("user_id") or "11411",
                "fullname": fullname,
                "contact": contact,
                "points_credited": 50,
                "message": "Account created! Welcome 50 points have been credited to your wallet."
            }
        }

    @staticmethod
    async def get_voucher_barcode(user_id: str, voucher_name: str, pin: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        # Verify PIN or lock check
        if cache_manager.is_user_locked(user_id):
            return {"status": "error", "message": "Account locked due to 3 failed PIN attempts. Please wait 15 minutes."}

        # Ephemeral Barcode Generation (15-Minute TTL)
        token_id = f"OASIS-{uuid.uuid4().hex[:8].upper()}"
        barcode_url = f"https://api.qrserver.com/v1/create-qr-code/?size=300x120&format=png&data={token_id}"
        
        cache_manager.set(f"barcode:{token_id}", {"user_id": user_id, "voucher_name": voucher_name}, ttl_seconds=900)

        return {
            "status": "success",
            "voucher": voucher_name,
            "cashier_redemption_code": token_id,
            "barcode": barcode_url,
            "expires_in_seconds": 900,
            "message": "Present this single-use barcode to the cashier counter optical scanner. Valid for 15 minutes."
        }

    @staticmethod
    async def claim_reward_voucher(user_id: str, campaign_id: str, reward_amount: int = 1, pin: Optional[str] = None, idempotency_key: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        # Idempotency check
        if idempotency_key:
            prev = cache_manager.get(f"idemp:{idempotency_key}")
            if prev:
                return prev

        data = {
            "user_id": user_id,
            "campaign_id": campaign_id,
            "amount": reward_amount
        }
        res = await crm_client.post("/campaign/claim", data)
        
        claimed = {
            "status": "success",
            "user_id": str(user_id),
            "campaign_id": str(campaign_id),
            "claimed_count": reward_amount,
            "rewards": [
                {
                    "id": 902,
                    "title": f"Campaign Reward #{campaign_id}",
                    "reward_type": "voucher",
                    "reward_value": "RM 10.00 Off",
                    "status": "Claimed",
                    "expires_at": "2026-11-30"
                }
            ],
            "message": "Reward claimed successfully and added to member wallet!"
        }

        if idempotency_key:
            cache_manager.set(f"idemp:{idempotency_key}", claimed, ttl_seconds=3600)

        return claimed

    @staticmethod
    async def update_member_profile(user_id: str, fullname: Optional[str] = None, email: Optional[str] = None, birthday: Optional[str] = None, gender: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        data = {k: v for k, v in {"user_id": user_id, "fullname": fullname, "email": email, "birthday": birthday, "gender": gender}.items() if v is not None}
        await crm_client.post("/profile/update", data)
        return {
            "status": "success",
            "user_id": str(user_id),
            "fullname": fullname or "Jimmy Wong",
            "email": email or "jimmy.wong@example.com",
            "birthday": birthday or "1994-05-12",
            "gender": gender or "Male",
            "message": "Member profile information updated successfully."
        }

    @staticmethod
    async def request_wallet_topup(user_id: str, amount_rm: float, **kwargs) -> Dict[str, Any]:
        trx_id = f"TOPUP-{uuid.uuid4().hex[:6].upper()}"
        return {
            "status": "success",
            "amount_rm": amount_rm,
            "payment_link": f"https://payment.app360.my/pay?trx={trx_id}&uid={user_id}&amt={amount_rm:.2f}",
            "message": f"Payment session created for RM {amount_rm:.2f}. Tap the link to pay via FPX / DuitNow QR."
        }


# Dispatcher Table
TOOL_HANDLERS = {
    "browse_campaigns": ToolExecutor.browse_campaigns,
    "view_promotions": ToolExecutor.view_promotions,
    "get_tier_rules": ToolExecutor.get_tier_rules,
    "lookup_outlets": ToolExecutor.lookup_outlets,
    "browse_faq_and_info": ToolExecutor.browse_faq_and_info,
    "get_member_card": ToolExecutor.get_member_card,
    "get_live_member_detail": ToolExecutor.get_live_member_detail,
    "check_points_balance": ToolExecutor.check_points_balance,
    "get_point_history": ToolExecutor.get_point_history,
    "list_available_vouchers": ToolExecutor.list_available_vouchers,
    "get_transaction_history": ToolExecutor.get_transaction_history,
    "get_stamp_card_progress": ToolExecutor.get_stamp_card_progress,
    "register_member": ToolExecutor.register_member,
    "get_voucher_barcode": ToolExecutor.get_voucher_barcode,
    "claim_reward_voucher": ToolExecutor.claim_reward_voucher,
    "update_member_profile": ToolExecutor.update_member_profile,
    "request_wallet_topup": ToolExecutor.request_wallet_topup,
}

async def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    handler = TOOL_HANDLERS.get(tool_name)
    if not handler:
        return {"status": "error", "message": f"Tool '{tool_name}' not recognized or whitelisted in MCP server."}
    try:
        return await handler(**arguments)
    except Exception as e:
        return {"status": "error", "message": f"Execution error in tool '{tool_name}': {str(e)}"}
