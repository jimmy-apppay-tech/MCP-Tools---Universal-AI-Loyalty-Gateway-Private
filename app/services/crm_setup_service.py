"""
Setup & Auto-Connector Service for Universal Loyalty Gateway.
Provides endpoints for:
1. Probing CRM API connectivity and discovering endpoints/forms.
2. Generating and validating custom CRM YAML configuration.
3. Live deploying and testing tenant configuration without server restart.
"""

import os
import re
import yaml
import httpx
import asyncio
import logging
from typing import Dict, Any, List, Optional
from app.services.tenant_manager import tenant_manager, DEFAULT_CONFIG_DIR

logger = logging.getLogger("crm_setup")

async def probe_crm_connection(
    base_url: str,
    api_key: str,
    auth_type: str = "header",
    header_name: str = "apikey"
) -> Dict[str, Any]:
    """Tests connectivity to the CRM API and scans for available forms and endpoints."""
    clean_url = base_url.strip().rstrip("/")
    if not clean_url.startswith("http://") and not clean_url.startswith("https://"):
        clean_url = f"https://{clean_url}"

    headers = {}
    if auth_type == "bearer":
        headers["Authorization"] = f"Bearer {api_key}"
    elif auth_type == "header":
        headers[header_name or "apikey"] = api_key
    elif auth_type == "basic":
        headers["Authorization"] = f"Basic {api_key}"

    results = {
        "connected": False,
        "status_code": None,
        "brand_name": "",
        "forms": [],
        "detected_endpoints": [],
        "effective_url": clean_url,
        "error": None
    }

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        # Check if /client is needed (e.g. App360 domain https://api.app360.biz.my)
        url_candidates = [clean_url]
        if not clean_url.endswith("/client"):
            url_candidates.append(f"{clean_url}/client")

        working_url = clean_url
        connected = False

        # 1. Test basic connectivity (Try common health / info / categories / user search endpoints)
        ping_paths = ["/post/info", "/form/details/1", "/tiers", "/search/user?keyword=test", "/post/category/promo", ""]

        for cand_url in url_candidates:
            for path in ping_paths:
                try:
                    r = await client.get(f"{cand_url}{path}", headers=headers, timeout=4.0)
                    if r.status_code in [200, 201]:
                        try:
                            data = r.json()
                            if isinstance(data, dict):
                                connected = True
                                working_url = cand_url
                                results["status_code"] = r.status_code
                                results["detected_endpoints"].append(path)
                                b_name = (
                                    data.get("brand_name") or
                                    data.get("brand", {}).get("name") if isinstance(data.get("brand"), dict) else None or
                                    data.get("data", {}).get("brand_name") if isinstance(data.get("data"), dict) else None
                                )
                                if b_name:
                                    results["brand_name"] = str(b_name)
                                break
                        except Exception:
                            # Returned HTML or non-JSON
                            continue
                except Exception:
                    continue
            if connected:
                break

        if not connected:
            # Try one fallback test with HEAD or GET root
            for cand_url in url_candidates:
                try:
                    r = await client.get(cand_url, headers=headers, timeout=4.0)
                    results["status_code"] = r.status_code
                    if r.status_code < 500:
                        working_url = cand_url
                        connected = True
                        break
                except Exception:
                    pass

        if not connected:
            results["error"] = f"Could not reach CRM API at {clean_url}. Please verify your API Domain and API Key."
            return results

        clean_url = working_url
        results["connected"] = True
        results["effective_url"] = clean_url

        # 2. Comprehensive CRM Form Discovery Engine
        # We probe multiple discovery vectors:
        # A. Direct form list endpoints
        # B. Content / Post pages that link forms (e.g. /post/info, /post/list, /posts)
        # C. Parallel probing across likely form ID spaces (1..35, 80..130, 200..220)
        discovered_forms = []
        seen_form_ids = set()

        def add_form_if_new(fid, name=None, desc=""):
            try:
                fid_int = int(fid)
            except Exception:
                return
            if fid_int in seen_form_ids:
                return
            seen_form_ids.add(fid_int)
            clean_name = str(name).strip() if name else f"Form {fid_int}"
            discovered_forms.append({
                "id": fid_int,
                "name": clean_name,
                "description": desc or ""
            })

        # A. Check explicit form listing endpoints
        list_endpoints = [
            "/forms",
            "/form/list",
            "/forms/list",
            "/post/form",
            "/form/all",
            "/custom_forms",
            "/v1/forms"
        ]
        for list_path in list_endpoints:
            try:
                rf = await client.get(f"{clean_url}{list_path}", headers=headers, timeout=2.5)
                if rf.status_code == 200:
                    data = rf.json()
                    raw_list = (
                        data.get("forms") 
                        or data.get("data") 
                        or data.get("items")
                        or data.get("posts", {}).get("data") 
                        or []
                    )
                    if isinstance(raw_list, list) and len(raw_list) > 0:
                        for item in raw_list:
                            if isinstance(item, dict) and "id" in item:
                                add_form_if_new(
                                    item["id"],
                                    item.get("name") or item.get("title") or item.get("form_name"),
                                    item.get("description") or ""
                                )
            except Exception:
                pass

        # B. Scrape /post/info and /posts for tabs/form links or dynamic forms
        for post_path in ["/post/info", "/posts", "/post/list"]:
            try:
                rp = await client.get(f"{clean_url}{post_path}", headers=headers, timeout=3.0)
                if rp.status_code == 200:
                    text_content = rp.text
                    # Extract any pattern like tabs/form/88, form/details/88, form_id: 88, "form_id": 88
                    found_ids = set(re.findall(r"(?:tabs/form/|form/details/|/form/|[\"']form_id[\"']\s*:\s*)(\d+)", text_content))
                    for fid_str in found_ids:
                        add_form_if_new(fid_str)
            except Exception:
                pass

        # C. Fast parallel probing for individual form details
        # Check standard IDs (1..150) and any scraped IDs that need names
        candidate_ids = set(range(1, 151))
        candidate_ids.add(201)
        candidate_ids.update(seen_form_ids)

        sem = asyncio.Semaphore(15)

        async def probe_single_form(fid: int):
            async with sem:
                try:
                    rf = await client.get(f"{clean_url}/form/details/{fid}", headers=headers, timeout=5.0)
                    if rf.status_code == 200:
                        data = rf.json()
                        if not isinstance(data, dict):
                            return None
                        form_obj = (
                            data.get("form")
                            or data.get("form_details")
                            or (data.get("data") if isinstance(data.get("data"), dict) else None)
                        )
                        if form_obj and isinstance(form_obj, dict):
                            has_form_keys = any(k in form_obj for k in ("id", "name", "title", "form_name", "custom_field", "fields"))
                            if has_form_keys:
                                fname = form_obj.get("name") or form_obj.get("title") or form_obj.get("form_name") or f"Form {fid}"
                                return {"id": int(form_obj.get("id", fid)), "name": fname, "description": form_obj.get("description") or ""}
                        if "custom_field" in data or "fields" in data:
                            return {"id": fid, "name": data.get("name") or data.get("title") or f"Form {fid}", "description": ""}
                except Exception:
                    return None
                return None

        tasks = [probe_single_form(fid) for fid in candidate_ids]
        probe_results = await asyncio.gather(*tasks, return_exceptions=True)
        for res in probe_results:
            if res and isinstance(res, dict) and "id" in res:
                add_form_if_new(res["id"], res.get("name"), res.get("description"))

        # Sort discovered forms by ID
        discovered_forms.sort(key=lambda x: x["id"])
        results["forms"] = discovered_forms
        return results


async def preview_crm_form(
    base_url: str,
    api_key: str,
    form_id: int,
    auth_type: str = "header",
    header_name: str = "apikey",
) -> Dict[str, Any]:
    """Fetches a single CRM form's fields for live preview in /setup."""
    clean_url = base_url.rstrip("/")
    headers = {"Accept": "application/json"}
    if auth_type == "bearer":
        headers["Authorization"] = f"Bearer {api_key}"
    else:
        headers[header_name] = api_key

    try:
        async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
            rf = await client.get(f"{clean_url}/form/details/{form_id}", headers=headers)
            if rf.status_code != 200:
                return {"success": False, "error": f"HTTP {rf.status_code}"}
            data = rf.json()
            if not isinstance(data, dict):
                return {"success": False, "error": "Invalid JSON response"}

            form_obj = data.get("form") if isinstance(data.get("form"), dict) else {}
            columns = (
                data.get("columns")
                or form_obj.get("columns")
                or data.get("custom_field")
                or data.get("fields")
                or []
            )
            if not isinstance(columns, list):
                columns = []

            fields = []
            for f in columns:
                if not isinstance(f, dict):
                    continue
                fields.append({
                    "name": f.get("name") or f.get("title") or "Unnamed",
                    "type": f.get("type") or "text",
                    "required": bool(f.get("required", 0)),
                    "options": f.get("select_options") or "",
                })
            return {
                "success": True,
                "form_id": form_id,
                "form_name": form_obj.get("name") or data.get("name") or f"Form {form_id}",
                "fields": fields,
            }
    except Exception as e:
        return {"success": False, "error": str(e)}


def generate_crm_yaml_content(
    tenant_id: str,
    brand_name: str,
    base_url: str,
    api_key: str,
    auth_type: str = "header",
    header_name: str = "apikey",
    currency: str = "RM",
    calling_code: str = "60",
    registration_form_id: Optional[int] = 1,
    profile_form_id: Optional[int] = 2,
    feedback_form_id: Optional[int] = None,
    feedback_url: Optional[str] = None,
    extra_forms: Optional[Dict[str, int]] = None
) -> str:
    """Generates the clean standard CRM YAML configuration string."""
    clean_url = base_url.rstrip("/")
    clean_tenant = re.sub(r"[^a-z0-9_-]", "", tenant_id.lower().strip()) or "custom_crm"
    clean_brand = brand_name.strip() or clean_tenant.capitalize()

    doc = {
        "provider": {
            "name": clean_brand,
            "description": f"Official {clean_brand} loyalty, rewards, and member CRM",
            "base_url": clean_url,
            "auth": {
                "type": auth_type,
                "header_name": header_name,
                "token_env": f"CRM_API_KEY_{clean_tenant.upper().replace('-', '_')}",
                "default_token": api_key.strip()
            }
        },
        "settings": {
            "brand_name": clean_brand,
            "program_name": clean_brand,
            "currency": currency,
            "calling_code": calling_code,
            "qr_code_prefix": f"{clean_tenant.upper()}-MEMBER-",
            "brand_color_primary": "#feb4b7",
            "brand_color_accent": "#e11d48",
            "brand_card_bg": "#feb4b7",
            "brand_text_color": "#ffffff",
            "registration_form_id": registration_form_id or 1,
            "profile_form_id": profile_form_id or 2,
        },
        "endpoints": {
            "user_login": {
                "method": "POST",
                "path": "/user/login",
                "response_mapping": {
                    "user_id": "user_id",
                    "message": "message",
                    "code": "code"
                }
            },
            "search_user": {
                "method": "GET",
                "path": "/search/user",
                "query_param_key": "keyword",
                "response_mapping": {
                    "users": "users.data|data|[]"
                }
            },
            "member_profile": {
                "method": "GET",
                "path": "/details/user/{user_id}",
                "response_mapping": {
                    "user_id": "user.id",
                    "fullname": "user.fullname",
                    "contact": "user.contact",
                    "email": "user.email",
                    "point_balance": "user.point|user.point_balance|0",
                    "balance": "user.balance|0.0",
                    "referral_code": "user.referral_code",
                    "registered_date": "user.created_at",
                    "card_expiry": "user.card_expiry",
                    "card_status": "user.card_status",
                    "birthday": "user.birthday",
                    "state_code": "user.state_code",
                    "qr_code": "user.qr_code",
                    "tier_name": "user.tier.name|user.type.name|Member",
                    "status": "user.status"
                }
            },
            "member_card": {
                "method": "GET",
                "path": "/user/card/{user_id}",
                "response_mapping": {
                    "cards": "cards.data|cards|[]"
                }
            },
            "point_history": {
                "method": "GET",
                "path": "/user/point/{user_id}",
                "response_mapping": {
                    "balance": "balance|0",
                    "records": "transactions.data|points.data|data|[]"
                }
            },
            "spend_history": {
                "method": "GET",
                "path": "/user/transaction/{user_id}",
                "response_mapping": {
                    "records": "transactions.data|spendings.data|data|[]"
                }
            },
            "user_vouchers": {
                "method": "GET",
                "path": "/user/reward/{user_id}",
                "response_mapping": {
                    "records": "rewards.data|vouchers.data|data|[]"
                }
            },
            "campaign_search": {
                "method": "GET",
                "path": "/campaign/search",
                "response_mapping": {
                    "campaigns": "campaigns.data|data|[]"
                }
            },
            "banners": {
                "method": "GET",
                "path": "/post/banner",
                "response_mapping": {
                    "banners": "posts.data|data|[]"
                }
            },
            "advertisements": {
                "method": "GET",
                "path": "/post/ad",
                "response_mapping": {
                    "advertisements": "posts.data|data|[]"
                }
            },
            "categories": {
                "method": "GET",
                "path": "/post/category/promo",
                "response_mapping": {
                    "categories": "categories.data|data|[]"
                }
            },
            "faq_and_info": {
                "method": "GET",
                "path": "/post/info",
                "response_mapping": {
                    "posts": "posts.data|data|[]"
                }
            },
            "tiers": {
                "method": "GET",
                "path": "/tiers",
                "response_mapping": {
                    "tiers": "result|tiers|[]"
                }
            },
            "stamp_card": {
                "method": "GET",
                "path": "/member/rewards/stamp",
                "query_param_key": "user_id",
                "default_query_params": {
                    "status": "available"
                },
                "response_mapping": {
                    "stamps": "rewards.data|stamps|[]"
                }
            },
            "outlet_categories": {
                "method": "GET",
                "path": "/outlet_categories",
                "response_mapping": {
                    "categories": "outlet_categories.data|data|[]"
                }
            },
            "outlet_category_details": {
                "method": "GET",
                "path": "/outlet_category/{category_id}",
                "response_mapping": {
                    "outlets": "outlet_category.outlets|outlets|[]"
                }
            },
            "dynamic_form": {
                "method": "GET",
                "path": "/form/details/{form_id}",
                "response_mapping": {
                    "form": "form",
                    "columns": "form.columns|form.form_field|[]"
                }
            },
            "register_member": {
                "method": "POST",
                "path": "/register",
                "response_mapping": {
                    "user_id": "user_id",
                    "code": "code",
                    "message": "message"
                }
            },
            "update_member": {
                "method": "POST",
                "path": "/profile/update",
                "response_mapping": {
                    "code": "code",
                    "message": "message"
                }
            }
        }
    }

    if feedback_form_id:
        doc["settings"]["feedback_form_id"] = feedback_form_id
    if extra_forms and isinstance(extra_forms, dict):
        doc["settings"]["extra_forms"] = extra_forms
    if feedback_url:
        doc["settings"]["feedback_form_url"] = feedback_url

    return yaml.dump(doc, sort_keys=False, default_flow_style=False, allow_unicode=True)


def save_and_activate_crm(tenant_id: str, yaml_text: str) -> Dict[str, Any]:
    """Writes the YAML file to config/crm/{tenant_id}.yaml and verifies tenant loading."""
    clean_tenant = re.sub(r"[^a-z0-9_-]", "", tenant_id.lower().strip())
    if not clean_tenant:
        return {"success": False, "error": "Invalid tenant ID."}

    os.makedirs(DEFAULT_CONFIG_DIR, exist_ok=True)
    target_path = os.path.join(DEFAULT_CONFIG_DIR, f"{clean_tenant}.yaml")

    try:
        # Validate syntax
        parsed = yaml.safe_load(yaml_text)
        if not isinstance(parsed, dict) or "provider" not in parsed:
            return {"success": False, "error": "Invalid YAML configuration structure."}

        with open(target_path, "w", encoding="utf-8") as f:
            f.write(yaml_text)

        # Invalidate in-memory cached driver and tenant cache
        with tenant_manager._lock:
            tenant_manager._drivers.pop(clean_tenant, None)
            tenant_manager._api_key_cache = None

        from app.core.cache import cache_manager
        # Wipe cached outlets, marketing, and member sessions for this tenant
        cache_manager.delete_prefix("dynamic_crm_outlets", tenant_id=clean_tenant)
        cache_manager.delete_prefix("dynamic_crm_all_outlets", tenant_id=clean_tenant)
        cache_manager.delete_prefix("mktg_schema", tenant_id=clean_tenant)
        cache_manager.delete_prefix("avail", tenant_id=clean_tenant)
        cache_manager.delete_prefix("identity_map", tenant_id=clean_tenant)

        # Trigger tenant manager fresh reload
        driver = tenant_manager.get_driver(clean_tenant)
        brand = driver.settings.get("brand_name", clean_tenant)

        return {
            "success": True,
            "tenant_id": clean_tenant,
            "brand_name": brand,
            "config_path": target_path
        }
    except Exception as e:
        return {"success": False, "error": f"Failed to save and activate configuration: {str(e)}"}
