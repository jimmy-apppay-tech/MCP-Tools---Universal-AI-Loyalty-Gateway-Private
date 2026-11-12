# Mission Briefing: Codex (Backend & Gateway Engineer)

> **Role:** Lead Backend Python Engineer & Gateway Developer  
> **Scope:** FastAPI endpoints, async CRM drivers, card rendering engine, Redis cache, and MCP tool definitions.  
> **Repository:** `Work 3 - MCP Tools - Universal AI Loyalty Gateway`  
> **Deployment:** Render auto-deploy on push to `origin/main`.  

---

## 1. Gateway Architecture & Stack

- **Framework**: FastAPI (Python 3.11+)
- **Core Files**:
  - `app/api/routes.py`: HTTP entry points, health check, `/api/mcp_runner`
  - `app/mcp/domains/account_lifecycle.py`: Member checking, profile enrichment, `brand_config` envelope, dynamic registration
  - `app/services/universal_crm_driver.py`: Configurable YAML driver connecting to CRM endpoints
  - `app/services/card_renderer.py`: HTML/CSS to PNG image generator for member cards & QR passes
  - `config/crm/app360.yaml`: Current live tenant CRM specification
- **Deployment**: Render Web Service (`render.yaml`, `Dockerfile`)

---

## 2. What Has Already Been Done

- Standardized `brand_config` envelope inside `check_availability` response:
  ```json
  {
    "status": "already_registered",
    "brand_name": "Oasis",
    "brand_config": {
      "brand_name": "Oasis",
      "currency": "RM",
      "allowed_media_hosts": ["app360.my", "digitaloceanspaces.com", "cloudinary.com"]
    },
    "registration_fields": [...]
  }
  ```
- Implemented parallel enrichment (`asyncio.gather` for points, vouchers, campaigns, promos) with strict timeouts to prevent n8n gateway timeouts.
- Cleaned root repository and organized loose debug scripts into `scripts/archive/` (git-ignored).

---

## 3. What We Need You (Codex) to Build & Implement

### Task 1: Investigate the QR Image Serving Performance
- **File**: `app/api/routes.py` and `app/services/card_renderer.py`
- **Objective**:
  - Ensure `/api/v2/member_qr/{phone}.png` responds in `< 100ms`.
  - Check HTTP caching headers: return `Cache-Control: public, max-age=3600` so Meta Cloud API does not re-render identical cards.
  - Verify that the endpoint serves a valid PNG with correct headers (`Content-Type: image/png`, `Content-Length`) so Meta's scraper never times out or drops the image.

### Task 2: Standardize Dynamic Error Envelope in `register` Action
- **File**: `app/mcp/domains/account_lifecycle.py` (`action == "register"`)
- **Objective**:
  - Normalize CRM error responses into a clean structured schema:
    ```json
    {
      "status": "error",
      "error": {
        "code": "PHONE_EXISTS",
        "message": "This phone number is already registered.",
        "raw": "..."
      }
    }
    ```
  - Ensure n8n never receives raw 500 HTML or unparsed text when a CRM registration fails.

### Task 3: Support Multi-Tenant Config Switching
- **File**: `app/services/universal_crm_driver.py`
- **Objective**:
  - Enable loading CRM YAML configs dynamically by tenant ID (e.g. `X-Tenant-ID` header or `tenant_id` query param), allowing multiple brands to run on one Gateway deployment.
