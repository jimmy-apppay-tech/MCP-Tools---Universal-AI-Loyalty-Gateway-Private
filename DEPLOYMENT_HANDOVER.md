# App360 MCP Gateway — Deployment Handover Guide

## 1. Repository
- **GitHub URL:** `https://github.com/apppay-dev/app360-mcp.git`
- **Branch:** `main`

---

## 2. Server Requirements & Setup
- **Python:** `3.11+`
- **Install dependencies:**
  ```bash
  pip install -r requirements.txt
  ```
- **Start command:**
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port 8000
  ```
  *(Run under `systemd`, `supervisor`, or Docker so it stays running and auto-restarts on reboot.)*
- **Health check endpoint:** `GET /health`

---

## 3. Environment Variables (`.env`)
Copy the secret values from the existing Render dashboard (do **not** commit `.env` to Git):

```env
CRM_API_KEY=<copy from Render>
CRM_CONFIG_PATH=config/crm/app360.yaml
ENVIRONMENT=production
ALLOWED_ORIGINS=https://n8n.app360.my,https://<new-company-domain>
# Optional (if Redis is used):
# REDIS_URL=<copy from Render>
```

> **Note:** `CRM_API_KEY` is also automatically accepted as the client Bearer token (`Authorization: Bearer <CRM_API_KEY>`).

---

## 4. Domain & Reverse Proxy (Nginx / Cloudflare)
- Point the company domain (HTTPS) to port `8000`.
- **Important for MCP (`/sse` and `/mcp`):**
  - Disable proxy buffering so streaming responses work properly:
    ```nginx
    proxy_buffering off;
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;
    ```

---

## 5. Key Endpoints
- **Streamable HTTP MCP:** `POST /mcp` (also `GET /mcp`, `DELETE /mcp`)
- **Legacy SSE MCP:** `GET /sse` & `POST /mcp/messages`
- **Health Check:** `GET /health`

---

## 6. Post-Deployment
Once the new domain is live, share the URL so we can update the n8n workflow (`qbs6EG2nSNfcB4w2`) to point from Render to the new company domain.
