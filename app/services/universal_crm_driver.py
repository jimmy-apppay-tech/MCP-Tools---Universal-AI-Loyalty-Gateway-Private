"""
Universal CRM Driver Engine.
Dynamically loads any CRM configuration from YAML, executes HTTP requests,
and maps response payloads using standard dot-notation paths with fallback support.
"""

import asyncio
import html as html_lib
import json
import os
import re
import urllib.parse
import yaml
import httpx
import logging
from contextvars import ContextVar
from typing import Dict, Any, Optional, List

_crm_call_counter: ContextVar[Optional[Dict[str, int]]] = ContextVar("crm_call_counter", default=None)


def reset_crm_call_counter() -> None:
    """Initialize a fresh per-request CRM call counter."""
    _crm_call_counter.set({})


def get_crm_call_counts() -> Dict[str, int]:
    """Return a copy of the current request's CRM call counts by endpoint."""
    counts = _crm_call_counter.get()
    return dict(counts) if counts is not None else {}

logger = logging.getLogger("universal_crm_driver")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_HTML_DETECT_RE = re.compile(
    r"^\s*(?:<!doctype\s+html|<html\b|<head\b|<body\b|<title\b|<script\b)|<(?:html|head|body|title|div|table|h1|p|pre)\b[^>]*>",
    re.IGNORECASE,
)
_HTML_SCRIPT_STYLE_RE = re.compile(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", re.IGNORECASE | re.DOTALL)
_HTML_TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def looks_like_html(text: Optional[str]) -> bool:
    """Return True if a response payload appears to contain raw HTML markup."""
    if not text:
        return False
    return bool(_HTML_DETECT_RE.search(str(text)))


def strip_html_to_text(text: Optional[str], max_len: int = 240) -> str:
    """Convert raw HTML or noisy markup into a bounded, plain-text summary."""
    raw = str(text or "").strip()
    if not raw:
        return ""
    title_match = _HTML_TITLE_RE.search(raw)
    title_text = ""
    if title_match:
        title_text = " ".join(html_lib.unescape(_HTML_TAG_RE.sub(" ", title_match.group(1))).split())
    cleaned = _HTML_SCRIPT_STYLE_RE.sub(" ", raw)
    cleaned = _HTML_TAG_RE.sub(" ", cleaned)
    cleaned = " ".join(html_lib.unescape(cleaned).split())
    if title_text and not cleaned.lower().startswith(title_text.lower()):
        cleaned = f"{title_text}: {cleaned}" if cleaned else title_text
    if len(cleaned) > max_len:
        return cleaned[: max_len - 3].rstrip() + "..."
    return cleaned


def _flatten_error_details(errors: Any) -> str:
    """Flatten nested dict/list validation errors into a concise human-readable string."""
    if isinstance(errors, str):
        return strip_html_to_text(errors) if looks_like_html(errors) else " ".join(errors.split())
    if isinstance(errors, list):
        parts = [_flatten_error_details(item) for item in errors]
        return "; ".join(p for p in parts if p)
    if isinstance(errors, dict):
        parts = []
        for k, v in errors.items():
            sub = _flatten_error_details(v)
            if sub:
                parts.append(f"{k}: {sub}" if k not in ("message", "error", "detail") else sub)
        return "; ".join(parts)
    return str(errors) if errors is not None else ""


def sanitize_crm_error(status_code: int, body_text: Optional[str], content_type: str = "") -> Dict[str, Any]:
    """Normalize non-2xx or HTML CRM responses so raw HTML never propagates downstream."""
    raw_text = str(body_text or "").strip()
    ct_lower = str(content_type or "").lower()

    parsed: Optional[Dict[str, Any]] = None
    if raw_text and ("json" in ct_lower or raw_text.startswith("{")):
        try:
            candidate = json.loads(raw_text)
            if isinstance(candidate, dict):
                parsed = candidate
        except Exception:
            parsed = None

    if parsed is not None:
        crm_code = parsed.get("code")
        raw_msg = parsed.get("message") or parsed.get("error") or parsed.get("detail")
        errors_detail = _flatten_error_details(parsed.get("errors"))
        if isinstance(raw_msg, (dict, list)):
            msg_text = _flatten_error_details(raw_msg)
        else:
            msg_text = str(raw_msg or "").strip()
        if looks_like_html(msg_text):
            msg_text = strip_html_to_text(msg_text)
        if errors_detail and errors_detail not in msg_text:
            msg_text = f"{msg_text} ({errors_detail})" if msg_text else errors_detail
        if not msg_text:
            msg_text = f"CRM returned HTTP {status_code} error."

        compact_raw = json.dumps(parsed, ensure_ascii=False)
        if looks_like_html(compact_raw):
            compact_raw = strip_html_to_text(compact_raw, max_len=300)
        elif len(compact_raw) > 300:
            compact_raw = compact_raw[:297] + "..."

        result: Dict[str, Any] = {
            "status": "error",
            "code": crm_code if crm_code is not None else status_code,
            "http_status": status_code,
            "message": msg_text,
            "raw": compact_raw,
        }
        if parsed.get("errors") is not None:
            result["errors"] = parsed.get("errors")
        return result

    if "html" in ct_lower or looks_like_html(raw_text):
        summary = strip_html_to_text(raw_text, max_len=240)
        return {
            "status": "error",
            "code": status_code,
            "http_status": status_code,
            "message": f"CRM upstream error (HTTP {status_code}).",
            "raw": summary or f"HTTP {status_code} HTML response",
        }

    plain_summary = " ".join(raw_text.split())
    if len(plain_summary) > 240:
        plain_summary = plain_summary[:237] + "..."
    return {
        "status": "error",
        "code": status_code,
        "http_status": status_code,
        "message": plain_summary or f"CRM returned HTTP {status_code}.",
        "raw": plain_summary or f"HTTP {status_code}",
    }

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
    def __init__(self, config_path: Optional[str] = None, tenant_id: Optional[str] = None):
        if not config_path:
            config_path = os.getenv("CRM_CONFIG_PATH", os.path.join(PROJECT_ROOT, "config", "crm", "app360.yaml"))
        elif not os.path.isabs(config_path) and not os.path.exists(config_path):
            abs_p = os.path.join(PROJECT_ROOT, config_path)
            if os.path.exists(abs_p):
                config_path = abs_p

        self.tenant_id = (tenant_id or "").strip().lower() or None
        self.config_path = config_path
        self.config_mtime = os.path.getmtime(config_path) if os.path.exists(config_path) else None
        self.config = self._load_config(config_path)
        self.provider = self.config.get("provider", {}) or {}
        self.settings = self.config.get("settings", {}) or {}
        self.endpoints = self.config.get("endpoints", {}) or {}
        self.base_url = str(self.provider.get("base_url", "") or "").rstrip("/")

        # Prepare Auth Headers & optional query-param auth
        self.auth_query_params: Dict[str, str] = {}
        self.headers = self._build_auth_headers()

        # Event-loop-scoped pooled HTTP client (reuses TLS/keepalive connections)
        self._client: Optional[httpx.AsyncClient] = None
        self._client_loop: Optional[asyncio.AbstractEventLoop] = None
        self._client_cls = httpx.AsyncClient

    def _load_config(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            logger.warning(f"Config file not found at {path}, creating empty fallback.")
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _resolve_auth_token(self, auth: Dict[str, Any]) -> str:
        token_env = auth.get("token_env") or auth.get("env_key")
        if token_env:
            if token_env == "CRM_API_KEY":
                return os.getenv("API_EXT_KEY") or os.getenv("CRM_API_KEY") or auth.get("default_token", "") or ""
            return os.getenv(token_env) or auth.get("default_token", "") or ""
        if self.tenant_id:
            tenant_env = f"CRM_API_KEY_{self.tenant_id.upper().replace('-', '_')}"
            if os.getenv(tenant_env):
                return os.getenv(tenant_env, "")
        if self.tenant_id in (None, "oasis", "app360"):
            return os.getenv("API_EXT_KEY") or os.getenv("CRM_API_KEY") or auth.get("default_token", "") or ""
        return auth.get("default_token", "") or ""

    def _build_auth_headers(self) -> Dict[str, str]:
        auth = self.provider.get("auth", {}) or {}
        auth_type = str(auth.get("type", "header")).strip().lower()
        token = self._resolve_auth_token(auth)

        headers = {
            "User-Agent": f"Universal-Loyalty-MCP-Gateway/2.0 ({self.provider.get('name', 'Generic')})"
        }

        if auth_type == "header":
            header_name = auth.get("header_name", "apikey")
            token_prefix = auth.get("token_prefix", "")
            headers[header_name] = f"{token_prefix}{token}" if token_prefix else token
        elif auth_type == "bearer":
            headers["Authorization"] = f"Bearer {token}"
        elif auth_type == "basic":
            headers["Authorization"] = f"Basic {token}"
        elif auth_type == "query_param":
            param_name = auth.get("param_name", "apikey")
            if token:
                self.auth_query_params[param_name] = token

        return headers

    def _get_pooled_client(self) -> Optional[httpx.AsyncClient]:
        # If httpx.AsyncClient was monkeypatched (e.g. in tests), let caller use `async with httpx.AsyncClient()`.
        if httpx.AsyncClient is not self._client_cls:
            return None
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return None
        if self._client is None or self._client.is_closed or self._client_loop is not loop:
            self._client = httpx.AsyncClient(
                timeout=12.0,
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=50),
            )
            self._client_loop = loop
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and not self._client.is_closed:
            try:
                await self._client.aclose()
            except Exception:
                pass
        self._client = None
        self._client_loop = None

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Retrieve a loyalty program setting from the active YAML."""
        return self.settings.get(key, default)

    async def _send_request(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        headers: Dict[str, Any],
        query_params: Optional[Dict[str, Any]],
        json_body: Optional[Dict[str, Any]],
    ) -> httpx.Response:
        if method == "GET":
            return await client.get(url, headers=headers, params=query_params)
        if method == "POST":
            return await client.post(url, headers=headers, json=json_body, params=query_params)
        return await client.request(method, url, headers=headers, json=json_body, params=query_params)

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
            encoded_val = urllib.parse.quote(str(v), safe="")
            raw_path = raw_path.replace(f"{{{k}}}", encoded_val)

        url = f"{self.base_url}/{raw_path.lstrip('/')}"
        method = cfg.get("method", "GET").upper()

        req_headers = {**self.headers, **(custom_headers or {})}
        default_q = cfg.get("default_query_params") if isinstance(cfg.get("default_query_params"), dict) else {}
        merged_query: Optional[Dict[str, Any]] = None
        if self.auth_query_params or default_q or query_params:
            merged_query = {**self.auth_query_params, **default_q, **(query_params or {})}

        try:
            pooled = self._get_pooled_client()
            if pooled is not None:
                res = await self._send_request(pooled, method, url, req_headers, merged_query, json_body)
            else:
                async with httpx.AsyncClient(timeout=12.0) as client:
                    res = await self._send_request(client, method, url, req_headers, merged_query, json_body)

            resp_headers = getattr(res, "headers", None) or {}
            content_type = str(resp_headers.get("content-type", "") or "")
            if res.status_code in (200, 201):
                try:
                    return res.json()
                except Exception:
                    if "html" in content_type.lower() or looks_like_html(res.text):
                        return sanitize_crm_error(res.status_code, res.text, content_type)
                    return {"status": "success", "raw": (res.text or "")[:400]}
            return sanitize_crm_error(res.status_code, res.text, content_type)
        except httpx.TimeoutException as e:
            logger.error(f"CRM call timed out [{method} {url}]: {e}")
            return {"status": "error", "code": "TIMEOUT", "message": "CRM request timed out.", "raw": str(e)[:240]}
        except Exception as e:
            logger.error(f"CRM call failed [{method} {url}]: {e}")
            raw_err = strip_html_to_text(str(e)) if looks_like_html(str(e)) else str(e)[:240]
            return {"status": "error", "code": "REQUEST_FAILED", "message": raw_err, "raw": raw_err}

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
        counts = _crm_call_counter.get()
        if counts is not None:
            counts[endpoint_key] = counts.get(endpoint_key, 0) + 1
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
