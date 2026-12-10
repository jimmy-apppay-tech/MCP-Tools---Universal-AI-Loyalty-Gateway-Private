# Universal AI Loyalty Gateway (MCP Server)

A FastAPI-based Model Context Protocol (MCP) gateway connecting AI agents, n8n workflows, and WhatsApp bots to the Loyalty & Member CRM (`app360`).

## Features

- **Multi-Tenant CRM Bridge** — Routes requests per tenant (`x-tenant-id`) to the configured CRM backend (`config/crm/app360.yaml`).
- **Member & Profile Management** — Member lookup, registration/lifecycle, and dynamic member pass/QR card rendering.
- **Vouchers & Rewards** — Active voucher listing, voucher photo rendering, catalog browsing, and reward/campaign redemption.
- **Marketing & Campaigns** — Banners, promotions, campaigns with enriched descriptions, and notifications.
- **Ledger, Stamps & Outlets** — Points/transaction history, stamp cards, and store/outlet lookups.
- **MCP & REST Runner** — Standardized `/mcp/read` and `/api/mcp_runner` endpoints for AI agents and automation tools (n8n, Postman).

## Prerequisites

- Python 3.10+
- `pip` (and `virtualenv` / `venv` recommended)
- Access to the target CRM API and credentials

## Docs and Links

- **MCP Spec (endpoints, headers, tools):** [Documentation/MCP_SPEC.md](Documentation/MCP_SPEC.md)
- **File Structure:** [Documentation/FILE_STRUCTURE.md](Documentation/FILE_STRUCTURE.md)

## Setup

### 1. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your environment values:

```env
CRM_BASE_URL=<INTERNAL_CRM_API_URL>
API_EXT_KEY=<CRM_EXTERNAL_KEY>
API_INT_KEY=<CRM_INTERNAL_KEY>
CRM_CONFIG_PATH=config/crm/app360.yaml
DEFAULT_TENANT_ID=oasis
ENVIRONMENT=production
ALLOWED_CLIENT_API_KEYS=<CLIENT_BEARER_TOKEN>
ALLOWED_ORIGINS=https://n8n.app360.my
PUBLIC_BASE_URL=https://mcp.app360.my
```

### 2. Authentication & Multi-Tenancy

All protected API/MCP requests require:

| Header | Description | Example |
|---|---|---|
| `Authorization` | Bearer token matching `ALLOWED_CLIENT_API_KEYS` or `API_EXT_KEY` | `Bearer <CLIENT_BEARER_TOKEN>` |
| `x-tenant-id` | Tenant identifier (falls back to `DEFAULT_TENANT_ID`) | `oasis` |
| `Content-Type` | JSON request body | `application/json` |

> **Note (Reverse Proxy / Caddy):** If deployed behind Caddy with `basic_auth`, exclude `/mcp/*`, `/api/*`, and `/health` from `basic_auth` so external clients (e.g. Postman, n8n) can authenticate with `Authorization: Bearer ...` without hitting a `401 Basic realm="restricted"` challenge.

## Core Endpoints

- `GET /health` — Health check
- `POST /mcp/read` — Read-only MCP tool execution
- `POST /api/mcp_runner` — General MCP tool runner (used by n8n workflows)
- `GET /api/v2/voucher_photo/...` — Dynamic voucher image rendering
- `GET /api/v2/member_pass/...` — Dynamic member pass / QR card rendering

See [Documentation/MCP_SPEC.md](Documentation/MCP_SPEC.md) for the full list of MCP tool schemas and request/response examples.

## Run Locally

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Security

Please do not commit `.env` or any API keys/credentials to version control.
