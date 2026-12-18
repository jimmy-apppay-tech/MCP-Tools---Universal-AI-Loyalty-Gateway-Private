"""Admin route authentication, SSRF URL validation, and log/trace scrubbing."""
import hashlib
import hmac
import ipaddress
import os
import re
import secrets
import socket
import time
from typing import Dict, Optional
from urllib.parse import urlparse

from fastapi import HTTPException, Query, Request

from app.core.config import settings

_PASSWORD_PATTERNS = [
    re.compile(r"(?i)(password|passwd|pwd|passcode|pin|secret|token)\s*[:=]\s*['\"]?([^\s,'\"]+)"),
    re.compile(r"(?i)(my\s+(?:password|pin|passcode)\s+is\s+)([^\s,.]+)"),
]


ADMIN_COOKIE = "gw_admin"
ADMIN_SESSION_TTL = int(os.getenv("ADMIN_SESSION_TTL_SECONDS", str(8 * 3600)))
_LOGIN_FAILS: Dict[str, list] = {}


def _admin_gate_open() -> bool:
    env = os.getenv("ENVIRONMENT", settings.ENVIRONMENT).strip().lower()
    return not (env == "production" and os.getenv("ENABLE_ADMIN_ROUTES", "").strip().lower() != "true")


def _cookie_sig(admin_key: str, exp: str) -> str:
    return hmac.new(admin_key.encode(), f"admin-session:{exp}".encode(), hashlib.sha256).hexdigest()


def make_admin_cookie(admin_key: str) -> str:
    exp = str(int(time.time()) + ADMIN_SESSION_TTL)
    return f"{exp}.{_cookie_sig(admin_key, exp)}"


def _valid_admin_cookie(request: Request, admin_key: str) -> bool:
    raw = request.cookies.get(ADMIN_COOKIE, "")
    try:
        exp, sig = raw.split(".", 1)
        return int(exp) > time.time() and hmac.compare_digest(sig, _cookie_sig(admin_key, exp))
    except Exception:
        return False


def require_admin(request: Request) -> str:
    """Admin access via API-key header (scripts) or signed cookie (browser login).

    Disabled in production unless ENABLE_ADMIN_ROUTES=true. Browser page loads without
    credentials are redirected to /admin/login.
    """
    if not _admin_gate_open():
        raise HTTPException(status_code=404, detail="Not found")

    admin_key = (os.getenv("ADMIN_KEY") or os.getenv("ADMIN_API_KEY") or "").strip()
    if not admin_key:
        raise HTTPException(status_code=403, detail="Admin API key is not configured.")

    auth_header = request.headers.get("Authorization", "")
    token = request.headers.get("X-API-Key", "").strip()
    if auth_header.startswith("Bearer "):
        token = auth_header.split("Bearer ", 1)[1].strip()

    if token and hmac.compare_digest(token, admin_key):
        return token
    if _valid_admin_cookie(request, admin_key):
        return "cookie"

    wants_html = "text/html" in request.headers.get("accept", "")
    if request.method == "GET" and wants_html and not request.url.path.startswith("/api/"):
        raise HTTPException(status_code=303, detail="Login required", headers={"Location": "/admin/login"})
    raise HTTPException(status_code=403, detail="Invalid Admin API Key.")


_LOGIN_HTML = """<!doctype html><html><head><meta charset="utf-8"><title>Admin login</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:system-ui,sans-serif;background:#fafcf9;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}
form{background:#fff;padding:28px;border:1px solid #e3e8e0;border-radius:12px;width:300px;display:flex;flex-direction:column;gap:12px}
input,button{padding:10px;font-size:1rem;border-radius:8px;border:1px solid #ccd3c8}button{background:#9af54b;border:0;font-weight:600;cursor:pointer}
#err{color:#c62828;font-size:.85rem;min-height:1em}</style></head><body>
<form onsubmit="return go(event)"><h3 style="margin:0">Admin login</h3>
<input id="k" type="password" placeholder="Admin key" autocomplete="current-password" required>
<div id="err"></div><button>Sign in</button></form>
<script>async function go(e){e.preventDefault();
const r=await fetch('/admin/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:k.value})});
if(r.ok){location.href='/dashboard';}else{err.textContent=r.status===429?'Too many attempts, try later':'Invalid key';}return false;}</script></body></html>"""


def build_admin_auth_router():
    from fastapi import APIRouter, Response
    from fastapi.responses import HTMLResponse

    r = APIRouter()

    @r.get("/admin/login", response_class=HTMLResponse)
    async def admin_login_page():
        if not _admin_gate_open():
            raise HTTPException(status_code=404, detail="Not found")
        return HTMLResponse(_LOGIN_HTML)

    @r.post("/admin/login")
    async def admin_login(request: Request, response: Response):
        if not _admin_gate_open():
            raise HTTPException(status_code=404, detail="Not found")
        admin_key = (os.getenv("ADMIN_KEY") or os.getenv("ADMIN_API_KEY") or "").strip()
        if not admin_key:
            raise HTTPException(status_code=403, detail="Admin API key is not configured.")
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        fails = [t for t in _LOGIN_FAILS.get(ip, []) if now - t < 900]
        if len(fails) >= 5:
            raise HTTPException(status_code=429, detail="Too many attempts.")
        try:
            body = await request.json()
        except Exception:
            body = {}
        supplied = str(body.get("key") or "")
        if not supplied or not hmac.compare_digest(supplied, admin_key):
            fails.append(now)
            _LOGIN_FAILS[ip] = fails
            raise HTTPException(status_code=403, detail="Invalid key.")
        _LOGIN_FAILS.pop(ip, None)
        secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
        response.set_cookie(ADMIN_COOKIE, make_admin_cookie(admin_key), httponly=True,
                            samesite="strict", secure=secure, max_age=ADMIN_SESSION_TTL)
        return {"success": True}

    @r.post("/admin/logout")
    async def admin_logout(response: Response):
        response.delete_cookie(ADMIN_COOKIE)
        return {"success": True}

    return r


def validate_crm_base_url(url: str) -> str:
    """Ensure base_url is HTTPS and does not resolve to private, loopback, or link-local IPs."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError("base_url must use https:// and include a valid hostname.")

    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve hostname '{parsed.hostname}': {exc}") from exc

    if not infos:
        raise ValueError(f"No DNS records found for '{parsed.hostname}'.")

    for info in infos:
        ip_str = info[4][0]
        ip = ipaddress.ip_address(ip_str)
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise ValueError(f"Blocked non-public IP address for '{parsed.hostname}'.")

    return url.strip()


def scrub_password_text(text: str) -> str:
    """Mask password/PIN-like values before storing chat traces."""
    if not text:
        return text
    cleaned = text
    for pat in _PASSWORD_PATTERNS:
        cleaned = pat.sub(lambda m: f"{m.group(1)}=[REDACTED]" if "=" not in m.group(0) and ":" not in m.group(0) and "is " not in m.group(1).lower() else f"{m.group(1)}[REDACTED]", cleaned)
    return cleaned


_EPHEMERAL_MEDIA_SECRET = secrets.token_hex(32)


def _get_media_secret() -> bytes:
    secret = (os.getenv("MEDIA_SIGNING_SECRET") or os.getenv("ADMIN_API_KEY") or "").strip()
    if not secret:
        secret = _EPHEMERAL_MEDIA_SECRET
    return secret.encode("utf-8")


def sign_media_params(
    user_id: str,
    ttl_seconds: int = 600,
    tenant_id: str = "",
    media_path: str = "",
) -> Dict[str, str]:
    """Generate short-lived HMAC query params (exp, sig) bound to tenant, path, user, and expiry."""
    exp = int(time.time()) + ttl_seconds
    msg = f"{tenant_id}:{media_path}:{user_id}:{exp}".encode("utf-8")
    sig = hmac.new(_get_media_secret(), msg, hashlib.sha256).hexdigest()
    return {"exp": str(exp), "sig": sig}


def verify_media_signature(
    user_id: str,
    exp: Optional[int],
    sig: Optional[str],
    tenant_id: str = "",
    media_path: str = "",
) -> None:
    """Verify HMAC signature and expiry for a media URL, raising 403 on failure."""
    if exp is None or not sig:
        raise HTTPException(status_code=403, detail="Missing media signature.")
    if exp < int(time.time()):
        raise HTTPException(status_code=403, detail="Media signature expired.")
    msg = f"{tenant_id}:{media_path}:{user_id}:{exp}".encode("utf-8")
    expected = hmac.new(_get_media_secret(), msg, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=403, detail="Invalid media signature.")


def require_media_signature(
    request: Request,
    user_id: str,
    exp: Optional[int] = Query(None),
    sig: Optional[str] = Query(None),
) -> None:
    """FastAPI dependency to enforce signed media URLs bound to tenant and path."""
    auth_header = request.headers.get("Authorization", "")
    token = request.headers.get("X-API-Key", "").strip()
    if auth_header.startswith("Bearer "):
        token = auth_header.split("Bearer ", 1)[1].strip()
    if token:
        from app.core.config import settings
        if any(hmac.compare_digest(token, k) for k in settings.get_allowed_keys_list()):
            return
    from app.services.tenant_manager import tenant_manager
    tenant_id = str(
        tenant_manager.get_current_tenant_id()
        or request.headers.get("x-tenant-id")
        or request.query_params.get("tenant_id")
        or ""
    ).strip()
    verify_media_signature(user_id, exp, sig, tenant_id=tenant_id, media_path=request.url.path)

