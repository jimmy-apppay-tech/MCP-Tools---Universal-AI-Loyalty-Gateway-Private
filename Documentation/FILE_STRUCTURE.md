# Project File Structure

```text
.
├── app/
│   ├── main.py                  # FastAPI entry point & tenant context middleware
│   ├── api/
│   │   └── routes.py            # MCP endpoints (/mcp, /sse, /mcp/messages), /health, and asset routes
│   ├── core/
│   │   ├── config.py            # Environment settings (OASIS_BASE_URL, CRM_API_KEY, etc.)
│   │   ├── audit_ledger.py      # Async SQLite audit logging (data/audit_ledger.db)
│   │   ├── cache.py             # Caching layer
│   │   └── security_vault.py    # Credential & security helpers
│   ├── mcp/
│   │   ├── registry.py          # Central registry & dispatcher for the 12 MCP tools
│   │   ├── consolidated_tools.py
│   │   ├── tools.py
│   │   └── domains/             # Modular tool implementations (member, vouchers, loyalty, outlets, etc.)
│   └── services/                # CRM client, tenant manager, card renderer, dynamic form engine
├── config/
│   └── crm/                     # YAML CRM adapter configurations (app360.yaml, template.yaml)
├── data/                        # Local runtime SQLite database (audit_ledger.db)
├── Documentation/
│   ├── MCP_SPEC.md              # MCP endpoints, headers, and 12 tools reference
│   └── FILE_STRUCTURE.md        # This file
├── tests/                       # Automated test suite
├── .env.example                 # Example environment variables
├── Dockerfile                   # Container build configuration
├── Procfile                     # Process start command
├── render.yaml                  # Render deployment configuration
├── requirements.txt             # Python dependencies
└── README.md                    # Project overview & quick start
```
