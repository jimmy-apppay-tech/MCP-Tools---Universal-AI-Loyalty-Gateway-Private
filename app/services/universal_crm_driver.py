"""
Universal CRM Driver Engine.
Dynamically loads any CRM configuration from YAML, executes HTTP requests,
and maps response payloads using standard dot-notation paths with fallback support.
"""

import os
import yaml
import httpx
import logging
from typing import Dict, Any, Optional, List, Union

logger = logging.getLogger("universal_crm_driver")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def get_nested_val(data: Any, path: str, default: Any = None) -> Any:
    """
    Extract nested value using dot notation and pipe fallback syntax:
    e.g. 'user.tier.name|user.type.name|VIP Member'
    - Tries each candidate left-to-right until a non-None, non-empty value is found.
    - If no candidate matches, returns default (or literal fallback if provided).
    """
    if not path or not isinstance(data, dict):
        return default

    candidates = [p.strip() for p in path.split("|")]
    for cand in candidates:
        keys = cand.split(".")
        curr = data
        found = True
        for k in keys:
            if isinstance(curr, dict) and k in curr:
                curr = curr[k]
            else:
                found = False
                break
        if found and curr is not None and curr != "":
            return curr

    # Check if last candidate is a literal string/number default
    last = candidates[-1]
    if "." not in last and last not in data:
        if last.isdigit():
            return int(last)
        if last == "[]":
            return []
        if last == "{}":
            return {}
        if last.lower() in ("true", "false"):
            return last.lower() == "true"
        return last

    return default

class UniversalCRMDriver:
    def __init__(self, config_path: Optional[str] = None):
        if not config_path:
            config_path = os.getenv("CRM_CONFIG_PATH", os.path.join(PROJECT_ROOT, "config", "crm", "app360.yaml"))
        elif not os.path.isabs(config_path) and not os.path.exists(config_path):
            abs_p = os.path.join(PROJECT_ROOT, config_path)
            if os.path.exists(abs_p):
                config_path = abs_p
        
        self.config_path = config_path
        self.config = self._load_config(config_path)
        self.provider = self.config.get("provider", {})
        self.settings = self.config.get("settings", {})
        self.endpoints = self.config.get("endpoints", {})
        self.base_url = self.provider.get("base_url", "").rstrip("/")
        
        # Prepare Auth Headers
        self.headers = self._build_auth_headers()

    def _load_config(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            logger.warning(f"Config file not found at {path}, creating empty fallback.")
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _build_auth_headers(self) -> Dict[str, str]:
        auth = self.provider.get("auth", {})
        auth_type = auth.get("type", "header")
        token_env = auth.get("token_env", "CRM_API_KEY")
        token = os.getenv(token_env) or auth.get("default_token", "")
        
        headers = {
            "User-Agent": f"Universal-Loyalty-MCP-Gateway/2.0 ({self.provider.get('name', 'Generic')})"
        }

        if auth_type == "header":
            header_name = auth.get("header_name", "apikey")
            headers[header_name] = token
        elif auth_type == "bearer":
            headers["Authorization"] = f"Bearer {token}"
        elif auth_type == "basic":
            headers["Authorization"] = f"Basic {token}"
            
        return headers

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Retrieve a loyalty program setting from the active YAML."""
        return self.settings.get(key, default)

    async def call_endpoint(
        self,
        endpoint_key: str,
        path_params: Optional[Dict[str, Any]] = None,
        query_params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        custom_headers: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Call any configured CRM endpoint dynamically."""
        cfg = self.endpoints.get(endpoint_key)
        if not cfg:
            raise ValueError(f"Endpoint '{endpoint_key}' is not defined in {self.config_path}")

        path_params = path_params or {}
        raw_path = cfg.get("path", "")
        for k, v in path_params.items():
            raw_path = raw_path.replace(f"{{{k}}}", str(v))

        url = f"{self.base_url}/{raw_path.lstrip('/')}"
        method = cfg.get("method", "GET").upper()

        req_headers = {**self.headers, **(custom_headers or {})}

        async with httpx.AsyncClient(timeout=12.0) as client:
            try:
                if method == "GET":
                    res = await client.get(url, headers=req_headers, params=query_params)
                elif method == "POST":
                    res = await client.post(url, headers=req_headers, json=json_body, params=query_params)
                else:
                    res = await client.request(method, url, headers=req_headers, json=json_body, params=query_params)

                if res.status_code in (200, 201):
                    try:
                        return res.json()
                    except Exception:
                        return {"status": "success", "raw": res.text}
                else:
                    return {"status": "error", "code": res.status_code, "message": res.text}
            except Exception as e:
                logger.error(f"CRM call failed [{method} {url}]: {e}")
                return {"status": "error", "message": str(e)}

    def extract_mapped(self, raw_data: Dict[str, Any], endpoint_key: str) -> Dict[str, Any]:
        """Extract standardized fields according to the YAML response_mapping."""
        cfg = self.endpoints.get(endpoint_key, {})
        mapping = cfg.get("response_mapping", {})
        result = {}
        for target_field, source_path in mapping.items():
            result[target_field] = get_nested_val(raw_data, source_path)
        return result

    async def call_and_map(
        self,
        endpoint_key: str,
        path_params: Optional[Dict[str, Any]] = None,
        query_params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        custom_headers: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """One-shot helper: Executes endpoint and returns mapped fields."""
        raw = await self.call_endpoint(
            endpoint_key,
            path_params=path_params,
            query_params=query_params,
            json_body=json_body,
            custom_headers=custom_headers
        )
        if not isinstance(raw, dict) or raw.get("status") == "error":
            return raw
        
        mapped = self.extract_mapped(raw, endpoint_key)
        mapped["_raw"] = raw
        return mapped

# Singleton Instance
crm_driver = UniversalCRMDriver()
