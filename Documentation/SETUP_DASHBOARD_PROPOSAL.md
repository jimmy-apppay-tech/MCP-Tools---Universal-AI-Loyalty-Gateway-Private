# Proposal: Admin Setup & Dashboard, Per-Tenant Folders (for review)

Status: **design only, nothing implemented.** (An auth prototype was written and reverted; see §7.)
Stack: FastAPI (`app/api/routes.py`, `app/main.py`), Jinja/HTML templates (`app/templates/dashboard.html`, `setup.html`), YAML-driven CRM driver per tenant, Redis/in-memory cache, `aiosqlite` available, deployed on DigitalOcean behind Caddy.

---

## 1. Goal
A multi-tenant gateway where a single **admin** can (a) onboard a new tenant via `/setup`, (b) switch between tenants in `/dashboard` and operate them (WhatsApp Flows, CRM forms, cache, tool health). Each tenant's secrets live in **its own folder / `.env`**.

Phasing decided by the owner:
1. **Phase 1 (now): admin-only.** No login, no client accounts.
2. Phase 2 (later): authentication.
3. Phase 3 (later): client accounts locked to their own tenant (edit own forms/flows, no credentials/setup).

---

## 2. Current implementation (verified in code)

### 2.1 Layout
```
.env                     # ONE shared file: API_EXT_KEY, API_INT_KEY, CRM_CONFIG_PATH,
                         # DEFAULT_TENANT_ID, ENVIRONMENT, ALLOWED_ORIGINS, PUBLIC_BASE_URL,
                         # WABA_ID, META_ACCESS_TOKEN
config/crm/app360.yaml   # Oasis tenant CRM mapping (served as "oasis" via legacy alias)
config/crm/template.yaml # template for new tenants
data/                    # audit_ledger.db, security.db, flow_registry.json
app/api/routes.py        # all endpoints incl. /dashboard, /setup (~3400 lines)
app/services/tenant_manager.py, crm_setup_service.py, flow_registry.py, ...
app/templates/dashboard.html, setup.html
```

### 2.2 Tenant resolution (`tenant_manager.py`)
- Tenants = `<config_dir>/<tenant>.yaml` (reserved names excluded). `DEFAULT_TENANT_ID` defaults to `oasis`.
- Tenant bound per request via a `ContextVar` (`set_current_tenant`, `tenant_context(tid)`).
- Gateway API key to tenant: `TENANT_API_KEYS_JSON`, `TENANT_API_KEY_<TENANT>`, or `gateway_api_key_env` in the tenant YAML.
- CRM driver and cache keys are already isolated per tenant.

### 2.3 Dashboard (`/dashboard`)
- Tenant chosen by `?tenant=` (JS: `params.get('tenant') || 'oasis'`); no dropdown.
- Manages: WhatsApp Flows (create/preview/publish/deprecate/delete), CRM form IDs, cache clear, MCP tool health.
- Endpoints accept `tenant_id` (query or JSON body): `forms`, `publish_custom_flow`, `active_flow`, `flow_status`, `publish_new_flow`, `manage_flow`, `clear_cache`, `/api/v2/flow/compiled_json`.
- **No authentication** (only exposed via Caddy).

### 2.4 Setup (`/setup`)
- `POST /api/v2/setup/probe` (test CRM + discover forms), `form_preview`, `generate_yaml`, `activate` (`save_and_activate_crm`, hot-activates YAML, no restart), `sync_meta_flow`, `meta_flows`.
- **No route writes secrets / `.env`**; adding secrets needs SSH + container restart.

### 2.5 Known gaps / smells
- Secrets are read with `os.getenv(...)` in many places (`WABA_ID`, `META_ACCESS_TOKEN`, `CRM_API_KEY`, `API_INT_KEY` in stamp/pass/QR/flow routes). So **Meta token and WABA are global**, which is wrong for multi-tenant.
- Dashboard `manage_flow` / `publish_custom_flow` have no tenant argument and use global Meta creds.
- `generate_yaml` / `activate` take `tenant_id` from the request body unvalidated beyond `save_and_activate_crm`.
- `routes.py` is a 3,400-line monolith.

---

## 3. Proposed design (Phase 1: admin only)

### 3.1 Folder-per-tenant secrets
```
.env                       # GLOBAL, non-tenant only: ENVIRONMENT, DEFAULT_TENANT_ID,
                           # PUBLIC_BASE_URL, ALLOWED_ORIGINS, REDIS_URL
config/crm/template.yaml   # new-tenant template
tenants/
  oasis/  tenant.yaml  .env     # CRM mapping; CRM key, gateway key, WABA_ID, META_ACCESS_TOKEN
  acme/   tenant.yaml  .env
data/
```
One running app reads all folders (**Option A**). The alternative, separate container per tenant (**Option B**, Option 4 of the earlier handover), is not chosen. It cannot support a single dashboard with a tenant dropdown.

### 3.2 Tenant-scoped env lookup
Replace `os.getenv("META_ACCESS_TOKEN")` with `tenant_manager.get_env(key, tenant_id=None)`:
1. Resolve tenant (explicit arg, else the request ContextVar, else `DEFAULT_TENANT_ID`).
2. Read `tenants/<tid>/.env` into an in-memory dict (NOT `os.environ`), cached with the file mtime. Re-read automatically on change, so **no restart**.
3. Missing secret → **error** (no fallback to the global `.env` for secrets, so one tenant can never use another's Meta token). Global `.env` is allowed only for non-secret settings.

Switching tenant never reloads files; the tenant ID only selects which cached dict is read.

Non-request contexts (webhooks resolved by gateway key/host, background tasks, startup) must pass the tenant explicitly.

### 3.3 Setup wizard (admin)
| Step | Input | Action |
|---|---|---|
| 1 Business | tenant slug, display name | create `tenants/<id>/` |
| 2 CRM | CRM type, base URL, API key, form IDs | probe + discover, generate `tenant.yaml` |
| 3 WhatsApp | WABA_ID, Meta token, phone number ID | validate against Meta Graph API |
| 4 Gateway key | none | auto-generate, show once, store |
| 5 Activate | confirm | write `tenant.yaml` + `.env`, hot-reload tenant |

The browser only ever receives **masked** secrets (`••••1234`). Secrets are only ever written, never read back.

### 3.4 Dashboard
- Sidebar **tenant dropdown** populated from `tenant_manager.list_tenants()`; selected tenant is shown in the header and sent on every call.
- Tabs: Overview/Health, WhatsApp Flows, CRM Forms, Credentials (rotate, masked), Cache.
- Setup state as a checklist (CRM connected / WhatsApp connected / Flow published).

### 3.5 Migration
Move `config/crm/app360.yaml` to `tenants/oasis/tenant.yaml`; move the Oasis secrets from the root `.env` to `tenants/oasis/.env`. Keep the legacy alias logic until migrated.

---

## 4. Later phases (not for now)
- **Auth:** admin login (session cookie, scrypt-hashed passwords, users table in SQLite) guarding `/dashboard`, `/setup`, `/api/v2/dashboard/*`, `/api/v2/setup/*`.
- **Client accounts:** `role=client` pinned to a `tenant_id` **server-side** (ignore any client-supplied tenant param). Clients may edit their own forms/flows, but not credentials, setup, or cache clear. The dropdown is hidden for them.

---

## 5. Risks / open questions for the reviewer
1. Plaintext `.env` per tenant on disk: acceptable with `chmod 600` + Docker volume, or should secrets be encrypted at rest (Fernet/DB with a master key)?
2. Is hot-reload by mtime sufficient and race-safe when `/setup` writes files (atomic write via temp file + rename)?
3. Number of `os.getenv` call sites to migrate. Is there a safe incremental path (a shim that logs a warning when a tenant-scoped key is read globally)?
4. Until auth exists, `/dashboard` and `/setup` are open and now also write secrets. Is a Caddy basic-auth stopgap enough, or should auth come before the secrets-writing setup?
5. Path-traversal and tenant-ID validation when creating folders from user input (`TENANT_ID_PATTERN` exists in `tenant_manager`).
6. Should `routes.py` be split (dashboard/setup into their own routers) before this work?
7. Webhook/gateway-key to tenant resolution when each tenant has its own key: any collision or timing-attack concerns (use constant-time compare)?

## 6. Suggested implementation order
1. `tenant_manager`: folder discovery, per-tenant env loader, `get_env`.
2. Migrate Oasis into `tenants/oasis/`; replace `os.getenv` call sites incrementally.
3. Dashboard tenant dropdown.
4. Setup wizard writing `tenant.yaml` + `.env`; credentials tab with masking.
5. Auth (Phase 2), then client accounts (Phase 3).

## 7. Note
An auth prototype (users table, session cookie, `require_admin` / `require_tenant_scope` dependencies) was drafted and **reverted** to keep Phase 1 admin-only. It can be reintroduced in Phase 2.
