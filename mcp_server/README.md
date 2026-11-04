# Standalone Universal CRM MCP Server

This folder contains the self-contained **Model Context Protocol (MCP)** server package. It can be handed off to other developers or teams to plug into any AI agent framework (Claude Desktop, Cursor, Antigravity, LangChain, CrewAI, AutoGen, etc.) without needing the admin dashboard or web frontend.

---

## 📁 Package Contents

| File | Purpose |
| :--- | :--- |
| `openapi_mcp.py` | **Production MCP 2.x Server**: Dynamic tool runner with tailored high-value tools + OpenAPI dynamic tools. Runs over standard I/O (`stdio`). |
| `dynamic_mcp.py` | **Dynamic Swagger/OpenAPI Parser**: Engine that inspects `swagger.json` and auto-registers endpoints as MCP tools. |
| `app360_mcp.py` | Fixed/core tools reference implementation for Oasis App360 CRM. |
| `swagger.json` | OpenAPI / Swagger specification of the target CRM API. (Swap this file to point to any new CRM). |
| `test_mcp_server.py` | Automated test suite verifying tool registration, schema parsing, and live endpoint calls. |
| `requirements.txt` | Python dependencies required to run the MCP server. |
| `.env.example` | Template for configuring API keys and base URLs. |

---

## 🚀 Quick Setup & Hand-off Instructions

### 1. Install Dependencies
```bash
cd mcp_server
pip install -r requirements.txt
```

### 2. Configure Environment (`.env`)
Create a `.env` file in this folder:
```env
CRM_NAME="Oasis App360"
CRM_BASE_URL="https://oasis.api.app360.my/client"
CRM_API_KEY="your_api_key_here"
CRM_AUTH_TYPE="apikey"
CRM_AUTH_HEADER="apikey"
SWAGGER_FILE="swagger.json"
```

### 3. Run Automated Verification Test
```bash
python test_mcp_server.py
```
Expected output:
```text
[TEST 1] Testing Swagger Auto-Discovery...
  --> PASSED: Successfully discovered and registered tools.
[TEST 2] Testing MCP list_tools() protocol...
  --> PASSED: MCP protocol correctly exposed tools with descriptions.
[TEST 3] Testing live member search tool execution...
  --> PASSED: Verified search tool exists.
============================================================
   ALL TESTS PASSED SUCCESSFULLY! (100% READY)
============================================================
```

---

## 🔌 Connecting to AI Clients

### A. Claude Desktop
Add this to your Claude Desktop config (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "universal-crm": {
      "command": "python",
      "args": [
        "c:/path/to/mcp_server/openapi_mcp.py"
      ],
      "env": {
        "CRM_NAME": "Oasis App360",
        "CRM_BASE_URL": "https://oasis.api.app360.my/client",
        "CRM_API_KEY": "your_api_key_here",
        "CRM_AUTH_TYPE": "apikey",
        "CRM_AUTH_HEADER": "apikey",
        "SWAGGER_FILE": "swagger.json"
      }
    }
  }
}
```

### B. Cursor IDE / Antigravity
Go to **Settings > Features > MCP**, click **Add New MCP Server**:
- **Name**: `crm-mcp`
- **Type**: `command`
- **Command**: `python c:/path/to/mcp_server/openapi_mcp.py`
