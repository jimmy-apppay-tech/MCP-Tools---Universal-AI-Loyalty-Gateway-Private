"""Tests for 01_SECURITY_LOCKDOWN.md Section 1: Admin routes, SSRF, and trace scrubbing."""
import socket
from fastapi.testclient import TestClient

from app.main import app
from app.core.admin_security import scrub_password_text, validate_crm_base_url

client = TestClient(app)


def test_admin_routes_require_admin_key(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")

    routes = [
        ("GET", "/setup"),
        ("GET", "/dashboard"),
        ("GET", "/debug"),
        ("GET", "/api/v2/debug/logs"),
        ("POST", "/api/v2/debug/trace_whatsapp"),
        ("POST", "/api/v2/setup/probe"),
        ("POST", "/api/v2/setup/activate"),
        ("POST", "/api/v2/dashboard/clear_cache"),
        ("GET", "/api/v2/dashboard/forms"),
        ("POST", "/api/v2/dashboard/publish_new_flow"),
        ("POST", "/api/v2/dashboard/manage_flow"),
        ("GET", "/api/v2/flow/compiled_json"),
    ]
    for method, path in routes:
        res = client.request(method, path)
        assert res.status_code == 403, f"{method} {path} returned {res.status_code}"

        res_bad = client.request(method, path, headers={"X-API-Key": "wrong-key"})
        assert res_bad.status_code == 403, f"{method} {path} with bad key returned {res_bad.status_code}"


def test_admin_routes_disabled_in_production_by_default(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("ENABLE_ADMIN_ROUTES", raising=False)
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")

    res = client.get("/dashboard", headers={"X-API-Key": "super-secret-admin-key"})
    assert res.status_code == 404


def test_activate_existing_tenant_requires_confirmation(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")
    monkeypatch.setattr("app.core.admin_security.validate_crm_base_url", lambda u: u)

    res = client.post(
        "/api/v2/setup/activate",
        headers={"X-API-Key": "super-secret-admin-key"},
        json={
            "tenant_id": "oasis",
            "yaml_content": "provider:\n  base_url: https://oasis.api.app360.my/client\n",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is False
    assert "confirm_overwrite" in data["error"]


def test_probe_blocks_ssrf_urls(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")

    for bad_url in [
        "http://169.254.169.254/latest/meta-data/",
        "http://localhost:8000",
        "https://127.0.0.1/admin",
        "https://10.0.0.5/internal",
        "https://169.254.169.254/latest",
    ]:
        res = client.post(
            "/api/v2/setup/probe",
            headers={"X-API-Key": "super-secret-admin-key"},
            json={"base_url": bad_url, "api_key": "dummy"},
        )
        assert res.status_code == 200
        assert res.json()["connected"] is False

    # Hostname resolving to a private IP must also be blocked
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda host, port: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.10", 0))],
    )
    try:
        validate_crm_base_url("https://internal.example.com")
        assert False, "Expected ValueError for private DNS resolution"
    except ValueError as exc:
        assert "Blocked non-public IP" in str(exc)


def test_admin_cookie_login_flow(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")
    c = TestClient(app)

    # Browser page without credentials redirects to login
    res = c.get("/dashboard", headers={"accept": "text/html"}, follow_redirects=False)
    assert res.status_code == 303
    assert res.headers["location"] == "/admin/login"

    # API call without credentials stays 403 (no redirect)
    assert c.get("/api/v2/dashboard/forms").status_code == 403

    # Wrong key rejected, no cookie
    bad = c.post("/admin/login", json={"key": "nope"})
    assert bad.status_code == 403
    assert "gw_admin" not in c.cookies

    # Correct key sets cookie, then pages and APIs work without headers
    ok = c.post("/admin/login", json={"key": "super-secret-admin-key"})
    assert ok.status_code == 200
    assert c.get("/api/v2/dashboard/tenants").status_code == 200

    # Tampered cookie rejected (clear first so the valid cookie isn't also sent)
    c.cookies.clear()
    c.cookies.set("gw_admin", "9999999999.deadbeef")
    assert c.get("/api/v2/dashboard/tenants").status_code == 403

    # Expired-but-correctly-signed cookie rejected
    from app.core.admin_security import _cookie_sig
    c.cookies.clear()
    c.cookies.set("gw_admin", f"1.{_cookie_sig('super-secret-admin-key', '1')}")
    assert c.get("/api/v2/dashboard/tenants").status_code == 403


def test_scrub_password_text():
    assert "[REDACTED]" in scrub_password_text("password=MySecret123")
    assert "MySecret123" not in scrub_password_text("password=MySecret123")
    assert "998877" not in scrub_password_text("my pin is 998877")


def test_autofix_webhook_requires_admin_and_size_limit(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")

    res = client.post("/api/v2/dashboard/autofix_flow", json={"flow_json": "{}"})
    assert res.status_code == 403

    res_big = client.post(
        "/api/v2/dashboard/autofix_flow",
        headers={"X-API-Key": "super-secret-admin-key"},
        content="x" * 70000,
    )
    assert res_big.status_code == 413


def test_production_refuses_missing_or_placeholder_secrets(monkeypatch):
    from app.core.config import Settings

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    s = Settings()
    try:
        s.validate_production_secrets()
        assert False, "Expected RuntimeError for missing ADMIN_API_KEY"
    except RuntimeError:
        pass


def test_media_routes_require_valid_signature(monkeypatch):
    import time
    from app.core.admin_security import sign_media_params

    for path in [
        "/api/v2/member_qr/60123456789.png",
        "/api/v2/statement/60123456789.pdf",
        "/api/v2/member_pass/60123456789.png",
    ]:
        res = client.get(path)
        assert res.status_code == 403, f"{path} without sig returned {res.status_code}"

        expired_exp = int(time.time()) - 10
        res_exp = client.get(f"{path}?exp={expired_exp}&sig=bad")
        assert res_exp.status_code == 403

        params = sign_media_params("60123456789", ttl_seconds=60)
        assert "exp" in params and "sig" in params
