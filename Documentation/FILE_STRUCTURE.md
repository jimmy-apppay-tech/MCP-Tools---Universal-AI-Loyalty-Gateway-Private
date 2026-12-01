# File Structure

```text
.
├── app/
│   ├── main.py                  # FastAPI app & tenant middleware
│   ├── api/routes.py            # MCP endpoints, /health, and image/asset routes
│   ├── core/                    # Config, cache, audit_ledger, security
│   ├── mcp/
│   │   ├── registry.py          # Registers the 12 MCP tools
│   │   └── domains/             # Tool handlers (member, vouchers, loyalty, outlets, etc.)
│   └── services/                # CRM client, tenant manager, card renderer, forms
├── config/crm/                  # CRM YAML configs (app360.yaml, template.yaml)
├── data/                        # Local SQLite DB (audit_ledger.db)
├── Documentation/
│   ├── MCP_SPEC.md              # Endpoints, headers, and tools list
│   └── FILE_STRUCTURE.md        # This file
├── tests/                       # Tests
├── .env.example                 # Sample env vars
├── Dockerfile
├── Procfile
├── render.yaml
├── requirements.txt
└── README.md
```
