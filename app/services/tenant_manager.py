"""
Multi-Tenant Universal Driver Manager.
Dynamically resolves and caches CRM drivers per tenant (e.g. 'oasis', 'shopify_store', 'salesforce_brand').
Reads configurations from config/crm/{tenant_id}.yaml with strict isolation and request-scoped ContextVar propagation.
"""

from contextlib import contextmanager
from contextvars import ContextVar, Token
import json
import os
import re
import threading
import logging
from typing import Dict, Iterator, List, Optional
import yaml
from app.services.universal_crm_driver import UniversalCRMDriver

logger = logging.getLogger("tenant_manager")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_CONFIG_DIR = os.path.join(PROJECT_ROOT, "config", "crm")

TENANT_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
RESERVED_TENANT_IDS = {"template", "default", "test"}
LEGACY_OASIS_ALIASES = {"oasis", "app360"}

_current_tenant_id: ContextVar[Optional[str]] = ContextVar("current_tenant_id", default=None)


class InvalidTenantError(ValueError):
    """Raised when a tenant identifier fails format validation."""


class TenantNotFoundError(LookupError):
    """Raised when a requested tenant configuration does not exist."""


class TenantAccessError(PermissionError):
    """Raised when an API key attempts to access a different tenant."""


class TenantCRMManager:
    def __init__(self, config_dir: Optional[str] = None):
        self.config_dir = config_dir or DEFAULT_CONFIG_DIR
        self.tenants_dir = os.getenv("TENANTS_DIR", "tenants")
        self._drivers: Dict[str, UniversalCRMDriver] = {}
        self._api_key_cache: Optional[tuple] = None
        self._env_cache: Dict[str, tuple] = {}
        self._lock = threading.RLock()
        self.default_tenant = (os.getenv("DEFAULT_TENANT_ID", "oasis") or "oasis").strip().lower()

    def normalize_tenant_id(self, tenant_id: Optional[str]) -> str:
        """Validate and normalize a tenant identifier against traversal and reserved names."""
        if tenant_id is None or not str(tenant_id).strip():
            tid = self.default_tenant
        else:
            tid = str(tenant_id).strip().lower()

        if tid in RESERVED_TENANT_IDS or not TENANT_ID_PATTERN.match(tid):
            raise InvalidTenantError(f"Invalid tenant identifier: '{tenant_id}'.")
        return tid

    def resolve_tenant_env_path(self, tenant_id: Optional[str] = None) -> str:
        """Resolve and verify tenants/<tid>/.env path inside tenants_dir."""
        tid = self.normalize_tenant_id(tenant_id)
        base_real = os.path.realpath(self.tenants_dir)
        candidate = os.path.realpath(os.path.join(base_real, tid, ".env"))
        if not candidate.startswith(base_real + os.sep):
            raise InvalidTenantError(f"Invalid tenant env path for '{tid}'.")
        return candidate

    def _load_tenant_env(self, tid: str) -> Dict[str, str]:
        env_path = self.resolve_tenant_env_path(tid)
        if not os.path.isfile(env_path):
            return {}
        st = os.stat(env_path)
        sig = (st.st_mtime_ns, st.st_size)
        with self._lock:
            cached = self._env_cache.get(tid)
            if cached and cached[0] == sig:
                return dict(cached[1])
            parsed: Dict[str, str] = {}
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    parsed[k.strip()] = v.strip().strip('"').strip("'")
            self._env_cache[tid] = (sig, parsed)
            return dict(parsed)

    def get_env(self, key: str, tenant_id: Optional[str] = None, required: bool = True) -> Optional[str]:
        """Read a tenant-scoped secret from tenants/<tid>/.env (no global .env fallback)."""
        tid = self.normalize_tenant_id(tenant_id if tenant_id is not None else self.get_current_tenant_id())
        env_map = self._load_tenant_env(tid)
        val = env_map.get(key)
        if val is None or val == "":
            if required:
                raise KeyError(f"Missing tenant secret '{key}' for tenant '{tid}'.")
            return None
        return val

    def write_tenant_env(self, tenant_id: str, updates: Dict[str, str]) -> str:
        """Atomically update tenants/<tid>/.env under a lock."""
        tid = self.normalize_tenant_id(tenant_id)
        env_path = self.resolve_tenant_env_path(tid)
        os.makedirs(os.path.dirname(env_path), exist_ok=True)
        with self._lock:
            current = self._load_tenant_env(tid)
            for k, v in updates.items():
                current[str(k).strip()] = str(v)
            tmp_path = f"{env_path}.tmp.{os.getpid()}"
            with open(tmp_path, "w", encoding="utf-8") as f:
                for k in sorted(current.keys()):
                    f.write(f"{k}={current[k]}\n")
            os.replace(tmp_path, env_path)
            try:
                os.chmod(env_path, 0o600)
            except Exception:
                pass
            self._env_cache.pop(tid, None)
        return env_path

    def get_current_tenant_id(self) -> str:
        """Return the active request's tenant ID, or default_tenant outside a request context."""
        active = _current_tenant_id.get()
        return active if active else self.default_tenant

    def set_current_tenant(self, tenant_id: Optional[str]) -> Token:
        """Bind a validated tenant ID to the current async execution context."""
        tid = self.normalize_tenant_id(tenant_id)
        return _current_tenant_id.set(tid)

    def reset_current_tenant(self, token: Token) -> None:
        """Restore the previous async execution context tenant binding."""
        _current_tenant_id.reset(token)

    @contextmanager
    def tenant_context(self, tenant_id: Optional[str]) -> Iterator[str]:
        """Context manager binding a tenant ID for synchronous or async execution."""
        tid = self.normalize_tenant_id(tenant_id)
        token = _current_tenant_id.set(tid)
        try:
            yield tid
        finally:
            _current_tenant_id.reset(token)

    def resolve_config_path(self, tenant_id: Optional[str] = None) -> str:
        """Resolve and verify the YAML config file path for a validated tenant."""
        tid = self.normalize_tenant_id(tenant_id)
        base_real = os.path.realpath(self.config_dir)
        candidate = os.path.realpath(os.path.join(base_real, f"{tid}.yaml"))
        if not candidate.startswith(base_real + os.sep):
            raise InvalidTenantError(f"Invalid tenant path for '{tid}'.")

        if os.path.isfile(candidate):
            return candidate

        # Explicit legacy alias only for Oasis / App360; unknown tenants must NEVER fall back to Oasis.
        if tid in LEGACY_OASIS_ALIASES or (tid == self.default_tenant and tid == "oasis"):
            app360_path = os.path.realpath(os.path.join(base_real, "app360.yaml"))
            if os.path.isfile(app360_path):
                return app360_path

        raise TenantNotFoundError(f"Tenant configuration '{tid}' not found.")

    def list_tenants(self) -> List[str]:
        """List configured tenant IDs in config_dir, excluding reserved templates."""
        if not os.path.isdir(self.config_dir):
            return []
        entries = sorted(os.listdir(self.config_dir))
        entry_set = set(entries)
        tenants: List[str] = []
        for entry in entries:
            if not entry.endswith(".yaml"):
                continue
            stem = entry[:-5].lower()
            if stem in RESERVED_TENANT_IDS or not TENANT_ID_PATTERN.match(stem):
                continue
            tenants.append("oasis" if stem == "app360" and "oasis.yaml" not in entry_set else stem)
        return tenants

    def _get_yaml_api_key_envs(self) -> Dict[str, str]:
        """Return cached mapping of {tenant_id: gateway_api_key_env} from YAML files."""
        dir_mtime = os.path.getmtime(self.config_dir) if os.path.isdir(self.config_dir) else None
        with self._lock:
            if self._api_key_cache and self._api_key_cache[0] == dir_mtime:
                return self._api_key_cache[1]
            mapping: Dict[str, str] = {}
            for tid in self.list_tenants():
                try:
                    cfg_path = self.resolve_config_path(tid)
                    with open(cfg_path, "r", encoding="utf-8") as f:
                        cfg = yaml.safe_load(f) or {}
                    provider = cfg.get("provider", {}) or {}
                    gw_key_env = provider.get("gateway_api_key_env")
                    if gw_key_env:
                        mapping[tid] = str(gw_key_env)
                except Exception:
                    continue
            self._api_key_cache = (dir_mtime, mapping)
            return mapping

    def resolve_tenant_for_api_key(self, token: Optional[str]) -> Optional[str]:
        """If an API key is explicitly bound to a tenant, return that tenant ID."""
        clean = str(token or "").strip()
        if not clean:
            return None

        raw_map = os.getenv("TENANT_API_KEYS_JSON", "").strip()
        if raw_map:
            try:
                parsed = json.loads(raw_map)
                if isinstance(parsed, dict) and clean in parsed:
                    return self.normalize_tenant_id(parsed[clean])
            except Exception as e:
                logger.warning(f"Invalid TENANT_API_KEYS_JSON configuration: {e}")

        yaml_key_envs = self._get_yaml_api_key_envs()
        for tid in self.list_tenants():
            env_name = f"TENANT_API_KEY_{tid.upper().replace('-', '_')}"
            expected = os.getenv(env_name, "").strip()
            if expected and clean == expected:
                return tid

    def resolve_tenant_env_path(self, tenant_id: Optional[str] = None) -> str:
        """Resolve and verify tenants/<tid>/.env path inside tenants_dir."""
        tid = self.normalize_tenant_id(tenant_id)
        base_real = os.path.realpath(self.tenants_dir)
        candidate = os.path.realpath(os.path.join(base_real, tid, ".env"))
        if not candidate.startswith(base_real + os.sep):
            raise InvalidTenantError(f"Invalid tenant env path for '{tid}'.")
        return candidate

    def _load_tenant_env(self, tid: str) -> Dict[str, str]:
        env_path = self.resolve_tenant_env_path(tid)
        if not os.path.isfile(env_path):
            return {}
        st = os.stat(env_path)
        sig = (st.st_mtime_ns, st.st_size)
        with self._lock:
            cached = self._env_cache.get(tid)
            if cached and cached[0] == sig:
                return dict(cached[1])
            parsed: Dict[str, str] = {}
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    parsed[k.strip()] = v.strip().strip('"').strip("'")
            self._env_cache[tid] = (sig, parsed)
            return dict(parsed)

    def get_env(self, key: str, tenant_id: Optional[str] = None, required: bool = True) -> Optional[str]:
        """Read a tenant-scoped secret from tenants/<tid>/.env (no global .env fallback)."""
        tid = self.normalize_tenant_id(tenant_id if tenant_id is not None else self.get_current_tenant_id())
        env_map = self._load_tenant_env(tid)
        val = env_map.get(key)
        if val is None or val == "":
            if required:
                raise KeyError(f"Missing tenant secret '{key}' for tenant '{tid}'.")
            return None
        return val

    def write_tenant_env(self, tenant_id: str, updates: Dict[str, str]) -> str:
        """Atomically update tenants/<tid>/.env under a lock."""
        tid = self.normalize_tenant_id(tenant_id)
        env_path = self.resolve_tenant_env_path(tid)
        os.makedirs(os.path.dirname(env_path), exist_ok=True)
        with self._lock:
            current = self._load_tenant_env(tid)
            for k, v in updates.items():
                current[str(k).strip()] = str(v)
            tmp_path = f"{env_path}.tmp.{os.getpid()}"
            with open(tmp_path, "w", encoding="utf-8") as f:
                for k in sorted(current.keys()):
                    f.write(f"{k}={current[k]}\n")
            os.replace(tmp_path, env_path)
            try:
                os.chmod(env_path, 0o600)
            except Exception:
                pass
            self._env_cache.pop(tid, None)
        return env_path

    def get_meta_credentials(self, tenant_id: Optional[str] = None) -> tuple:
        """Return (waba_id, meta_token) for a tenant from tenants/<tid>/.env.

        Never falls back to another tenant's values. Temporary migration fallback to the
        global .env applies ONLY to the default 'oasis' tenant.
        """
        tid = self.normalize_tenant_id(tenant_id if tenant_id is not None else self.get_current_tenant_id())
        waba = self.get_env("WABA_ID", tenant_id=tid, required=False) or ""
        token = (
            self.get_env("META_ACCESS_TOKEN", tenant_id=tid, required=False)
            or self.get_env("WHATSAPP_ACCESS_TOKEN", tenant_id=tid, required=False)
            or ""
        )
        if tid == "oasis" and (not waba or not token):
            waba = waba or os.getenv("WABA_ID", "").strip()
            token = token or (os.getenv("META_ACCESS_TOKEN") or os.getenv("WHATSAPP_ACCESS_TOKEN") or os.getenv("META_WA_ACCESS_TOKEN") or "").strip()
        return waba.strip(), token.strip()

    def resolve_tenant_env_path(self, tenant_id: Optional[str] = None) -> str:
        """Resolve and verify tenants/<tid>/.env path inside tenants_dir."""
        tid = self.normalize_tenant_id(tenant_id)
        base_real = os.path.realpath(self.tenants_dir)
        candidate = os.path.realpath(os.path.join(base_real, tid, ".env"))
        if not candidate.startswith(base_real + os.sep):
            raise InvalidTenantError(f"Invalid tenant env path for '{tid}'.")
        return candidate

    def _load_tenant_env(self, tid: str) -> Dict[str, str]:
        env_path = self.resolve_tenant_env_path(tid)
        if not os.path.isfile(env_path):
            return {}
        st = os.stat(env_path)
        sig = (st.st_mtime_ns, st.st_size)
        with self._lock:
            cached = self._env_cache.get(tid)
            if cached and cached[0] == sig:
                return dict(cached[1])
            parsed: Dict[str, str] = {}
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    parsed[k.strip()] = v.strip().strip('"').strip("'")
            self._env_cache[tid] = (sig, parsed)
            return dict(parsed)

    def get_env(self, key: str, tenant_id: Optional[str] = None, required: bool = True) -> Optional[str]:
        """Read a tenant-scoped secret from tenants/<tid>/.env (no global .env fallback)."""
        tid = self.normalize_tenant_id(tenant_id if tenant_id is not None else self.get_current_tenant_id())
        env_map = self._load_tenant_env(tid)
        val = env_map.get(key)
        if val is None or val == "":
            if required:
                raise KeyError(f"Missing tenant secret '{key}' for tenant '{tid}'.")
            return None
        return val

    def write_tenant_env(self, tenant_id: str, updates: Dict[str, str]) -> str:
        """Atomically update tenants/<tid>/.env under a lock."""
        tid = self.normalize_tenant_id(tenant_id)
        env_path = self.resolve_tenant_env_path(tid)
        os.makedirs(os.path.dirname(env_path), exist_ok=True)
        with self._lock:
            current = self._load_tenant_env(tid)
            for k, v in updates.items():
                current[str(k).strip()] = str(v)
            tmp_path = f"{env_path}.tmp.{os.getpid()}"
            with open(tmp_path, "w", encoding="utf-8") as f:
                for k in sorted(current.keys()):
                    f.write(f"{k}={current[k]}\n")
            os.replace(tmp_path, env_path)
            try:
                os.chmod(env_path, 0o600)
            except Exception:
                pass
            self._env_cache.pop(tid, None)
        return env_path
        return None

    def resolve_tenant_from_host(self, host: Optional[str]) -> Optional[str]:
        """Resolve a tenant from a request Host subdomain only when a matching config exists."""
        if not host:
            return None
        hostname = host.split(":", 1)[0].strip().lower()
        if not hostname or hostname in ("localhost", "127.0.0.1") or hostname.replace(".", "").isdigit():
            return None
        labels = hostname.split(".")
        if len(labels) < 3:
            return None
        sub = labels[0]
        if sub in ("www", "api") or sub in RESERVED_TENANT_IDS or not TENANT_ID_PATTERN.match(sub):
            return None
        candidate = os.path.join(self.config_dir, f"{sub}.yaml")
        if os.path.isfile(candidate):
            return sub
        if sub in LEGACY_OASIS_ALIASES and os.path.isfile(os.path.join(self.config_dir, "app360.yaml")):
            return "oasis" if sub == "oasis" else "app360"
        return None

    def resolve_request_tenant(
        self,
        header_tenant: Optional[str] = None,
        query_tenant: Optional[str] = None,
        body_tenant: Optional[str] = None,
        host: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> str:
        """Resolve and authorize tenant ID for an incoming HTTP request."""
        key_tenant = self.resolve_tenant_for_api_key(api_key)
        explicit = header_tenant or query_tenant or body_tenant

        if explicit and str(explicit).strip():
            tid = self.normalize_tenant_id(explicit)
            if key_tenant and tid != key_tenant:
                raise TenantAccessError(f"API key is restricted to tenant '{key_tenant}', cannot access '{tid}'.")
        elif key_tenant:
            tid = key_tenant
        else:
            host_tenant = self.resolve_tenant_from_host(host)
            tid = host_tenant if host_tenant else self.default_tenant

        # Verify tenant configuration actually exists (never silently leak Oasis)
        self.resolve_config_path(tid)
        return tid

    def resolve_tenant_env_path(self, tenant_id: Optional[str] = None) -> str:
        """Resolve and verify tenants/<tid>/.env path inside tenants_dir."""
        tid = self.normalize_tenant_id(tenant_id)
        base_real = os.path.realpath(self.tenants_dir)
        candidate = os.path.realpath(os.path.join(base_real, tid, ".env"))
        if not candidate.startswith(base_real + os.sep):
            raise InvalidTenantError(f"Invalid tenant env path for '{tid}'.")
        return candidate

    def _load_tenant_env(self, tid: str) -> Dict[str, str]:
        env_path = self.resolve_tenant_env_path(tid)
        if not os.path.isfile(env_path):
            return {}
        st = os.stat(env_path)
        sig = (st.st_mtime_ns, st.st_size)
        with self._lock:
            cached = self._env_cache.get(tid)
            if cached and cached[0] == sig:
                return dict(cached[1])
            parsed: Dict[str, str] = {}
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    parsed[k.strip()] = v.strip().strip('"').strip("'")
            self._env_cache[tid] = (sig, parsed)
            return dict(parsed)

    def get_env(self, key: str, tenant_id: Optional[str] = None, required: bool = True) -> Optional[str]:
        """Read a tenant-scoped secret from tenants/<tid>/.env (no global .env fallback)."""
        tid = self.normalize_tenant_id(tenant_id if tenant_id is not None else self.get_current_tenant_id())
        env_map = self._load_tenant_env(tid)
        val = env_map.get(key)
        if val is None or val == "":
            if required:
                raise KeyError(f"Missing tenant secret '{key}' for tenant '{tid}'.")
            return None
        return val

    def write_tenant_env(self, tenant_id: str, updates: Dict[str, str]) -> str:
        """Atomically update tenants/<tid>/.env under a lock."""
        tid = self.normalize_tenant_id(tenant_id)
        env_path = self.resolve_tenant_env_path(tid)
        os.makedirs(os.path.dirname(env_path), exist_ok=True)
        with self._lock:
            current = self._load_tenant_env(tid)
            for k, v in updates.items():
                current[str(k).strip()] = str(v)
            tmp_path = f"{env_path}.tmp.{os.getpid()}"
            with open(tmp_path, "w", encoding="utf-8") as f:
                for k in sorted(current.keys()):
                    f.write(f"{k}={current[k]}\n")
            os.replace(tmp_path, env_path)
            try:
                os.chmod(env_path, 0o600)
            except Exception:
                pass
            self._env_cache.pop(tid, None)
        return env_path

    def get_driver(self, tenant_id: Optional[str] = None) -> UniversalCRMDriver:
        """Retrieve or instantiate a CRM driver for the requested or current context tenant."""
        target = tenant_id if tenant_id is not None else self.get_current_tenant_id()
        tid = self.normalize_tenant_id(target)
        config_path = self.resolve_config_path(tid)
        current_mtime = os.path.getmtime(config_path)

        with self._lock:
            cached = self._drivers.get(tid)
            if cached and cached.config_path == config_path and cached.config_mtime == current_mtime:
                return cached

            driver = UniversalCRMDriver(config_path=config_path, tenant_id=tid)
            self._drivers[tid] = driver
            return driver

    async def aclose_all(self) -> None:
        """Close pooled HTTP clients across all cached tenant drivers."""
        with self._lock:
            drivers = list(self._drivers.values())
        for drv in drivers:
            await drv.aclose()


# Global multi-tenant manager
tenant_manager = TenantCRMManager()
