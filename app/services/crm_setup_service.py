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
    clean_url = base_url.rstrip("/")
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
        "error": None
    }

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        # 1. Test basic connectivity (Try common health / info / categories / user search endpoints)
        ping_paths = ["/post/info", "/post/category/promo", "/search/user?keyword=test", "/tiers", "/health", ""]
        connected = False

        for path in ping_paths:
            try:
                r = await client.get(f"{clean_url}{path}", headers=headers)
                if r.status_code in [200, 201, 400, 404]:
                    results["status_code"] = r.status_code
                    if r.status_code in [200, 201]:
                        connected = True
                        results["detected_endpoints"].append(path)
                        try:
                            data = r.json()
                            if isinstance(data, dict):
                                # Extract potential brand name
                                b_name = (
                                    data.get("brand_name") or
                                    data.get("brand", {}).get("name") if isinstance(data.get("brand"), dict) else None or
                                    data.get("data", {}).get("brand_name") if isinstance(data.get("data"), dict) else None
                                )
                                if b_name:
                                    results["brand_name"] = str(b_name)
                        except Exception:
                            pass
                        break
            except Exception as e:
                continue

        if not connected:
            # Try one fallback test with HEAD or GET root
            try:
                r = await client.get(clean_url, headers=headers)
                results["status_code"] = r.status_code
                if r.status_code < 500:
                    connected = True
            except Exception as e:
                results["error"] = f"Could not reach CRM API at {clean_url}: {str(e)}"
                return results

        results["connected"] = connected

        # 2. Probe for CRM Forms (e.g. /form/details/1..10, /forms, /form/list)
        discovered_forms = []
        
        # Check explicit form list endpoints if any
        for list_path in ["/forms", "/form/list", "/post/form"]:
            try:
                rf = await client.get(f"{clean_url}{list_path}", headers=headers)
                if rf.status_code == 200:
                    data = rf.json()
                    raw_list = data.get("forms") or data.get("data") or data.get("posts", {}).get("data") or []
                    if isinstance(raw_list, list) and len(raw_list) > 0:
                        for item in raw_list:
                            if isinstance(item, dict) and "id" in item:
                                discovered_forms.append({
                                    "id": item["id"],
                                    "name": item.get("name") or item.get("title") or f"Form {item['id']}",
                                    "description": item.get("description") or ""
                                })
                        break
            except Exception:
                pass

        # If list endpoint not found, probe common IDs /form/details/1..10
        if not discovered_forms:
            probe_ids = [1, 2, 3, 4, 5, 110, 111, 112, 113, 114]
            for fid in probe_ids:
                try:
                    rf = await client.get(f"{clean_url}/form/details/{fid}", headers=headers)
                    if rf.status_code == 200:
                        data = rf.json()
                        form_obj = data.get("form") or (data.get("data") if isinstance(data.get("data"), dict) and "id" in data.get("data") else None)
                        if form_obj and isinstance(form_obj, dict):
                            discovered_forms.append({
                                "id": form_obj.get("id", fid),
                                "name": form_obj.get("name") or form_obj.get("title") or f"Form {fid}",
                                "description": form_obj.get("description") or ""
                            })
                except Exception:
                    continue

        results["forms"] = discovered_forms
        return results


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
    feedback_url: Optional[str] = None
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
            }
        }
    }

    if feedback_form_id:
        doc["settings"]["feedback_form_id"] = feedback_form_id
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

        # Trigger tenant manager refresh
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
