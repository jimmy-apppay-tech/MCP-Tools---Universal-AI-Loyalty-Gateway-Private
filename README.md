# Loyalty Gateway MCP

FastAPI MCP server connecting AI agents to the Loyalty & Member CRM.

- **MCP Spec (endpoints, headers, tools):** [Documentation/MCP_SPEC.md](Documentation/MCP_SPEC.md)
- **File Structure:** [Documentation/FILE_STRUCTURE.md](Documentation/FILE_STRUCTURE.md)

## Setup

Copy `.env.example` to `.env` and fill in your internal CRM details:

```env
CRM_BASE_URL=<INTERNAL_CRM_API_URL>
CRM_API_KEY=<INTERNAL_CRM_API_KEY>
CRM_CONFIG_PATH=config/crm/app360.yaml
ENVIRONMENT=production
```

## Run

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
