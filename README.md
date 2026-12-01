# Universal AI Loyalty Gateway (MCP)

A FastAPI-based **Model Context Protocol (MCP)** gateway connecting AI agents to Loyalty & Member CRMs via standardized tools, multi-tenant isolation, and Streamable HTTP / SSE transports.

> **For team handoff & integration:** See [Documentation/MCP_SPEC.md](Documentation/MCP_SPEC.md) for endpoints, headers, and the 12 MCP tools reference.

---

## Endpoints

| Purpose | Method | Path |
| :--- | :--- | :--- |
| **MCP Streamable HTTP** | `POST` | `/mcp` |
| **MCP SSE Stream** | `GET` | `/sse` |
| **MCP SSE Messages** | `POST` | `/mcp/messages` |
| **Health Check** | `GET` | `/health` |

---

## Configuration

Copy `.env.example` to `.env` and set your internal CRM API credentials:

```env
CRM_BASE_URL=<INTERNAL_CRM_API_URL>
CRM_API_KEY=<INTERNAL_CRM_API_KEY>
CRM_CONFIG_PATH=config/crm/app360.yaml
ENVIRONMENT=production
```

---

## Project Structure

- `app/main.py` — FastAPI entry point & tenant context middleware
- `app/api/routes.py` — MCP HTTP/SSE endpoints, health check, and asset routes
- `app/mcp/registry.py` — Central registry for the 12 enterprise MCP tools
- `app/mcp/domains/` — Modular tool implementations (member, vouchers, loyalty, outlets, marketing, support, forms)
- `config/crm/` — YAML-based CRM adapter configurations
- `Documentation/` — MCP spec and integration guides
- `tests/` — Automated test suite

---

## Quick Start

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
