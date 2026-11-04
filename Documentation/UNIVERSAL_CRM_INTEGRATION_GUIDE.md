# Universal AI Loyalty Gateway (MCP) - Developer & Integration Guide
**Version:** 2.0.0 | **Author:** Google DeepMind / Advanced Agentic Coding Architecture | **Scope:** Production

---

## Table of Contents
1. [Architecture Overview](#1-architecture-overview)
2. [How to Implement a New CRM](#2-how-to-implement-a-new-crm)
3. [How to Switch CRMs (Single-Tenant & Multi-Tenant)](#3-how-to-switch-crms)
4. [How to Add New MCP Tools (Domain Decoupled)](#4-how-to-add-new-mcp-tools)
5. [Response Mapping Syntax & Features](#5-response-mapping-syntax--features)
6. [Best Practices & Security Guardrails](#6-best-practices--security-guardrails)

---

## 1. Architecture Overview

The **Universal AI Loyalty Gateway** decouples AI Agents (WhatsApp, n8n, Claude, OpenAI) from specific Loyalty & Member CRM APIs. 

```
┌─────────────────────────────────────────────────────────────┐
│              WhatsApp / n8n / AI Agent Layer                │
│    (Calls unified tools: get_member_profile, vouchers, etc.)│
└──────────────────────────────┬──────────────────────────────┘
                               │ JSON-RPC / REST (/api/mcp_runner)
┌──────────────────────────────▼──────────────────────────────┐
│                  Universal MCP Server Layer                 │
│         app/mcp/registry.py & app/mcp/domains/*.py          │
└──────────────────────────────┬──────────────────────────────┘
                               │ Tenant Driver
┌──────────────────────────────▼──────────────────────────────┐
│                    Universal CRM Driver                     │
│              (app/services/universal_crm_driver.py)         │
└──────────────────────────────┬──────────────────────────────┘
                               │ Reads active profile
┌──────────────────────────────▼──────────────────────────────┐
│                   YAML Driver Profiles                      │
│     config/crm/app360.yaml  |  config/crm/salesforce.yaml   │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTPS / REST
┌──────────────────────────────▼──────────────────────────────┐
│                      Target Live CRM API                    │
│           (Oasis App360, Salesforce, HubSpot, StoreHub)     │
└─────────────────────────────────────────────────────────────┘
```

### Core Benefits
* **Zero Agent Changes:** When switching CRMs, the AI Agent prompt and tool calls in n8n remain 100% untouched.
* **Declarative Mapping:** CRM-specific endpoints, auth methods, and JSON paths live exclusively in YAML profiles.
* **Zero-Trust Security Vault:** Sensitive user operations (like voucher redemptions) are protected by a standalone PBKDF2 HMAC-SHA256 6-digit PIN vault (`data/security.db`), completely decoupled from external CRM password limitations.

---

## 2. How to Implement a New CRM

Connecting to a new CRM requires **no Python code changes**—only a new YAML configuration profile.

### Step 1: Copy the Profile Template
Duplicate `config/crm/template.yaml` and name it after your new CRM:
```powershell
cp config/crm/template.yaml config/crm/salesforce.yaml
```

### Step 2: Configure the 3 Core Sections in the YAML File

#### Section A: Identity & Authentication
```yaml
name: "Salesforce Loyalty Cloud"
version: "1.0.0"
description: "Universal Driver profile for Salesforce Member & Rewards API"

base_url: "https://your-org.my.salesforce.com/services/data/v60.0"

auth:
  type: "bearer"              # Options: 'bearer', 'header', 'query_param', 'basic'
  token_env: "SALESFORCE_API_KEY"  # Environment variable name inside .env
  header_name: "Authorization"     # HTTP Header key (defaults to 'Authorization')
  token_prefix: "Bearer "          # Prefix added before token
```

#### Section B: Endpoint Mapping (The 19 Standard Actions)
Map your new CRM's URL paths and response fields to the standard internal keys:

```yaml
endpoints:
  # Action 1: Search customer by phone, email, or name
  search_user:
    path: "/commerce/loyalty/members/search"
    method: "GET"
    requires_auth: true
    response_mapping:
      users: "records | data.members | members"

  # Action 2: Retrieve full member profile, points, and wallet balance
  member_profile:
    path: "/commerce/loyalty/members/{user_id}"
    method: "GET"
    requires_auth: true
    response_mapping:
      id: "id | member_id"
      fullname: "first_name + ' ' + last_name | name | display_name"
      contact: "mobile_phone | phone | contact"
      email: "email_address | email"
      point_balance: "loyalty_points.current | points | balance"
      balance: "wallet.currency_balance | balance"
      tier_name: "tier.name | membership_tier"
      qr_code: "digital_pass.qr_data | member_code"

  # Action 3: Retrieve available vouchers
  user_vouchers:
    path: "/commerce/loyalty/members/{user_id}/vouchers"
    method: "GET"
    requires_auth: true
    response_mapping:
      records: "vouchers | coupons | data.records"

  # Action 4: Register a new customer
  register_member:
    path: "/commerce/loyalty/members"
    method: "POST"
    requires_auth: true
    response_mapping:
      user_id: "id | member_id"
      code: "statusCode | status"
```

#### Section C: Business Settings & Ratios
```yaml
settings:
  points_to_cash_ratio: 0.01      # 100 points = $1.00 cash rebate
  qr_code_prefix: "MEMBER-"       # Default prefix for generated digital pass QR
  default_tier: "Silver"          # Fallback tier name if not provided
```

---

## 3. How to Switch CRMs

### Approach 1: Global Switch via `.env` (Single Tenant)
To switch the primary CRM for the entire server:

1. Open your `.env` file:
   ```bash
   ACTIVE_CRM_PROFILE=salesforce
   SALESFORCE_API_KEY=your_live_api_token_here
   ```
2. Restart the gateway server:
   ```powershell
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
3. Verify live connection:
   ```powershell
   python cli.py test-driver salesforce
   ```

### Approach 2: Dynamic Multi-Tenant Switching (Per Request)
If your agency or enterprise runs multiple client brands simultaneously on one server, pass the tenant header on every HTTP request:

```http
POST /api/mcp_runner HTTP/1.1
Host: your-gateway.up.railway.app
X-Tenant-ID: salesforce
Content-Type: application/json

{
  "tool": "get_member_profile",
  "user_id": "60175704922"
}
```
* **Request 1:** `X-Tenant-ID: app360` $\rightarrow$ Queries Oasis CRM.
* **Request 2:** `X-Tenant-ID: salesforce` $\rightarrow$ Queries Salesforce CRM.

---

## 4. How to Add New MCP Tools

Every MCP tool is decoupled into an independent domain module inside `app/mcp/domains/`.

### Step 1: Create the Domain Module
Create `app/mcp/domains/dining_reservation.py`:

```python
"""
Domain Module: Dining Table Reservation
"""
from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id

SCHEMA = {
    "name": "book_table_reservation",
    "description": "Book a dining table reservation at an outlet for a member.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Member mobile phone or CRM User ID"
            },
            "outlet_id": {
                "type": "string",
                "description": "Outlet identifier where reservation is placed"
            },
            "pax": {
                "type": "integer",
                "description": "Number of dining guests"
            },
            "booking_time": {
                "type": "string",
                "description": "Reservation datetime (YYYY-MM-DD HH:MM)"
            }
        },
        "required": ["user_id", "outlet_id", "pax", "booking_time"]
    }
}

async def execute(
    user_id: Optional[str] = None,
    outlet_id: Optional[str] = None,
    pax: int = 1,
    booking_time: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    if not user_id:
        return {"status": "error", "message": "user_id is required."}

    actual_uid = await resolve_user_id(user_id)
    driver = tenant_manager.get_driver()

    payload = {
        "user_id": actual_uid,
        "outlet_id": outlet_id,
        "pax": pax,
        "booking_time": booking_time
    }

    # Calls endpoint defined in active YAML profile
    res = await driver.call_and_map("create_reservation", json_body=payload)
    return {
        "status": "success",
        "booking_id": res.get("booking_id"),
        "message": f"Table reserved successfully for {pax} pax at {booking_time}!"
    }
```

### Step 2: Register in `app/mcp/registry.py`
Add your new tool to `app/mcp/registry.py`:

```python
# 1. Import SCHEMA and execute function
from app.mcp.domains.dining_reservation import SCHEMA as RES_SCHEMA, execute as exec_res

# 2. Add to CONSOLIDATED_TOOL_SCHEMAS list
CONSOLIDATED_TOOL_SCHEMAS = [
    # ... existing schemas ...
    RES_SCHEMA,
]

# 3. Add to CONSOLIDATED_EXECUTORS dictionary
CONSOLIDATED_EXECUTORS = {
    # ... existing executors ...
    "book_table_reservation": exec_res,
}
```

### Step 3: Test Live via CLI or HTTP
```powershell
python cli.py run-tool book_table_reservation '{"user_id": "60175704922", "outlet_id": "1", "pax": 2, "booking_time": "2026-11-05 19:30"}'
```

---

## 5. Response Mapping Syntax & Features

The Universal Driver parser supports sophisticated expressions to normalize messy third-party APIs:

| Syntax Feature | Example in YAML | Description |
| :--- | :--- | :--- |
| **Dot Notation** | `data.wallet.points` | Traverses nested JSON objects safely. |
| **Pipe Fallback (`\|`)** | `fullname \| name \| display_name` | Tries `fullname`; if missing, tries `name`; then `display_name`. |
| **String Concatenation** | `first_name + ' ' + last_name` | Combines multiple fields into a single unified string. |
| **Wildcard Array Extraction** | `records.*.voucher_code` | Extracts fields across lists of dictionaries. |

---

## 6. Best Practices & Security Guardrails

1. **Keep Secrets in `.env`:** Never write API keys or passwords directly inside YAML profile files. Use the `token_env` property.
2. **Never Store Plaintext PINs:** Always route PIN verification through `security_vault.verify_pin(user_id, pin)`.
3. **Idempotency on Redemptions:** Always pass an `idempotency_key` (UUID) when redeeming vouchers or burning points to prevent double-charging on network retries.
4. **Phone Standardization:** Always normalize incoming phone numbers to international format (`601...` for Malaysia) before executing queries.
