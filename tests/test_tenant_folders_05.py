"""Tests for 05_TENANT_FOLDERS_AND_ADMIN.md: per-tenant .env, isolation, traversal, and tenant list."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.tenant_manager import TenantCRMManager, InvalidTenantError

client = TestClient(app)


def test_per_tenant_env_isolation_and_no_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("TENANTS_DIR", str(tmp_path))
    monkeypatch.setenv("META_ACCESS_TOKEN", "global-should-never-be-used")

    tm = TenantCRMManager()
    tm.write_tenant_env("alpha", {"META_ACCESS_TOKEN": "alpha-tok", "WABA_ID": "111"})
    tm.write_tenant_env("beta", {"WABA_ID": "222"})

    assert tm.get_env("META_ACCESS_TOKEN", tenant_id="alpha") == "alpha-tok"
    assert tm.get_env("WABA_ID", tenant_id="beta") == "222"

    with pytest.raises(KeyError):
        tm.get_env("META_ACCESS_TOKEN", tenant_id="beta")


def test_per_tenant_env_hot_reloads_on_edit(tmp_path, monkeypatch):
    monkeypatch.setenv("TENANTS_DIR", str(tmp_path))
    tm = TenantCRMManager()
    tm.write_tenant_env("alpha", {"CRM_API_KEY": "v1"})
    assert tm.get_env("CRM_API_KEY", tenant_id="alpha") == "v1"

    tm.write_tenant_env("alpha", {"CRM_API_KEY": "v2-updated"})
    assert tm.get_env("CRM_API_KEY", tenant_id="alpha") == "v2-updated"


def test_tenant_id_rejects_traversal_and_reserved(tmp_path, monkeypatch):
    monkeypatch.setenv("TENANTS_DIR", str(tmp_path))
    tm = TenantCRMManager()
    for bad in ["../escape", "/etc/passwd", "template", "default", "a/b"]:
        with pytest.raises(InvalidTenantError):
            tm.resolve_tenant_env_path(bad)


def test_meta_credentials_are_per_tenant_no_cross_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("TENANTS_DIR", str(tmp_path))
    monkeypatch.setenv("WABA_ID", "global-waba")
    monkeypatch.setenv("META_ACCESS_TOKEN", "global-token")

    tm = TenantCRMManager()
    tm.write_tenant_env("acme", {"WABA_ID": "acme-waba", "META_ACCESS_TOKEN": "acme-token"})

    assert tm.get_meta_credentials("acme") == ("acme-waba", "acme-token")
    # A tenant with no credentials must NOT inherit the global/oasis ones
    assert tm.get_meta_credentials("beta") == ("", "")
    # Only oasis may use the temporary global fallback
    assert tm.get_meta_credentials("oasis") == ("global-waba", "global-token")


def test_whatsapp_status_reports_flag_without_secrets(tmp_path, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")
    monkeypatch.setenv("TENANTS_DIR", str(tmp_path))
    monkeypatch.delenv("WABA_ID", raising=False)
    monkeypatch.delenv("META_ACCESS_TOKEN", raising=False)
    from app.services.tenant_manager import tenant_manager as tm
    monkeypatch.setattr(tm, "tenants_dir", str(tmp_path))
    tm._env_cache.clear()

    # The app rejects unknown tenants up front, so use the existing 'oasis' tenant.
    h = {"X-API-Key": "super-secret-admin-key"}
    missing = client.get("/api/v2/setup/whatsapp_status?tenant_id=oasis", headers=h).json()
    assert missing["configured"] is False

    tm.write_tenant_env("oasis", {"WABA_ID": "123456", "META_ACCESS_TOKEN": "tok-secret"})
    ok = client.get("/api/v2/setup/whatsapp_status?tenant_id=oasis", headers=h).json()
    assert ok["configured"] is True
    assert "tok-secret" not in str(ok) and "123456" not in str(ok)


def test_dashboard_tenants_endpoint_requires_admin(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-key")

    res = client.get("/api/v2/dashboard/tenants")
    assert res.status_code == 403

    res_ok = client.get("/api/v2/dashboard/tenants", headers={"X-API-Key": "super-secret-admin-key"})
    assert res_ok.status_code == 200
    assert res_ok.json()["success"] is True
    assert isinstance(res_ok.json()["tenants"], list)
