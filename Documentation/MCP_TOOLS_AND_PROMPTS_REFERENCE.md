# Universal AI Loyalty Gateway & MCP Tools Reference Architecture

> **Master Reference Document**: Any changes, updates, or integrations with MCP tools, endpoints, CRM drivers, or the n8n AI Concierge must refer to this document as the single source of truth.

---

## 1. Clean Directory Structure

```text
MCP-Tools---Universal-AI-Loyalty-Gateway/
├── app/
│   ├── main.py                          # FastAPI application entry point, lifespan, & routing
│   ├── api/
│   │   └── routes.py                    # Visual pass endpoints, /setup dashboard, & /api/mcp_runner
│   ├── core/
│   │   ├── config.py                    # Environment settings, CRM API keys, database paths
│   │   ├── cache.py                     # Safe memory cache manager (used for transient security, zero cache on live outlets)
│   │   ├── audit_ledger.py              # Cryptographic SHA-256 tamper-evident transaction ledger
│   │   └── security_vault.py            # Salted PBKDF2 PIN hashing & 15-minute anti-brute-force lockouts
│   ├── mcp/
│   │   ├── registry.py                  # MCP Domain Registry & request dispatcher
│   │   ├── consolidated_tools.py        # Domain aggregator for LLM tool manifests
│   │   ├── utils/
│   │   │   └── resolver.py              # Zero-trust identity resolution (phone/ID to actual UID)
│   │   └── domains/                     # Domain Tool Implementations
│   │       ├── account_lifecycle.py     # check_availability, register, update_profile, advertisements, campaigns
│   │       ├── member_profile.py        # get_member_profile (points, rebate, pass URL, active status)
│   │       ├── vouchers.py              # list_available_vouchers, manage_voucher_redemption
│   │       ├── loyalty_rules.py         # Dynamic earning/redemption math & tier thresholds
│   │       ├── outlets.py               # lookup_outlets (100% LIVE fetch, Google Maps links, operating hours)
│   │       ├── marketing.py             # explore_offers_and_faq (campaigns, banners, advertisements, deals)
│   │       ├── ledger_history.py        # get_member_history (points transactions, audit records)
│   │       ├── forms.py                 # Dynamic CRM form schema inspection
│   │       ├── support.py               # Customer care & support ticket routing
│   │       └── skill_loader.py          # get_skill_guide (modular execution guidelines)
│   ├── services/
│   │   ├── tenant_manager.py            # Multi-tenant runtime configuration loader & hot-reloader
│   │   ├── universal_crm_driver.py      # Abstract connector matching arbitrary CRM endpoints
│   │   ├── crm_client.py                # HTTP client for live CRM network requests
│   │   ├── crm_setup_service.py         # Automated CRM probing, discovery, & YAML configuration generator
│   │   ├── card_renderer.py             # Pillow visual image generator (branded member pass & stamp cards)
│   │   └── dynamic_form_engine.py       # Dynamic form validation and CRM field submission engine
│   └── templates/                       # Visual HTML pass templates & /setup configuration UI
├── config/
│   └── crm/                             # Dynamic tenant CRM YAML files (app360.yaml, oasis.yaml, etc.)
├── Documentation/                       # Official guides and architecture references
├── requirements.txt                     # Production Python dependencies
├── render.yaml                          # Render deployment configuration
└── README.md                            # High-level overview
```

---

## 2. MCP Tools Directory & Capabilities

All tools are accessible via `POST /api/mcp_runner` with payload:
```json
{
  "tool": "<tool_name>",
  "args": { ... },
  "user_id": "<phone_number_or_uid>"
}
```

| Tool Name | Domain File | Description | Core Parameters & Return Value |
| :--- | :--- | :--- | :--- |
| **`manage_member_account`** | [`account_lifecycle.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/account_lifecycle.py) | Full member onboarding, profile maintenance, and instant availability check with live marketing context. | • **Actions**: `check_availability`, `register`, `update_profile`, `get_form`<br>• **Returns**: `status`, `member_name`, `point_balance`, `wallet_balance`, `campaigns`, `promotions`, `advertisements`, and dynamic profile schema. |
| **`get_member_profile`** | [`member_profile.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/member_profile.py) | Real-time member snapshot: points, rebate, card status, and branded pass URL. | • **Parameters**: `user_id` (phone number or UID)<br>• **Returns**: Member points, cash rebate, tier info, and generated pass image URL. |
| **`list_available_vouchers`** | [`vouchers.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/vouchers.py) | Fetches active vouchers in wallet or vouchers available to claim. | • **Parameters**: `user_id`, `filter_type` (`wallet` or `claimable`)<br>• **Returns**: Array of vouchers with titles, discount value, terms, and expiry dates. |
| **`manage_voucher_redemption`** | [`vouchers.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/vouchers.py) | Safe 2-step voucher operations: quote points cost, claim with PIN, redeem at POS. | • **Actions**: `quote`, `claim`, `redeem`<br>• **Parameters**: `voucher_id`, `pin` (for claiming)<br>• **Returns**: Transaction status, redemption barcode, or points deducted. |
| **`lookup_outlets`** | [`outlets.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/outlets.py) | **Zero Memory Cache**: Live-fetches from full CRM store directory (`/user/outlets` and categories) in real-time. | • **Parameters**: `state_or_city` (e.g. `'Selangor'`, `'Puchong'`), `keyword`<br>• **Returns**: Up to 3 clean branch cards with address, hours, and Google Maps directions link. |
| **`explore_offers_and_faq`** | [`marketing.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/marketing.py) | Active promotions, campaigns, advertisement posters, banners, and brand FAQ. | • **Parameters**: `category` (`campaigns`, `deals`, `banners`, `advertisements`, `faq`)<br>• **Returns**: Structured lists of posters, banners, titles, and dates. |
| **`get_member_history`** | [`ledger_history.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/ledger_history.py) | Audit ledger of points earnings, burns, and redemptions. | • **Parameters**: `user_id`, `limit` (default: 5)<br>• **Returns**: Timestamped points activities and balance changes. |
| **`get_skill_guide`** | [`skill_loader.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/skill_loader.py) | Reads modular markdown instructions for complex execution paths. | • **Parameters**: `skill` (`cards`, `redemption`, `registration`) |

---

## 3. Core Operational & Architectural Rules

### A. Zero Memory Caching on Outlets
* **Rule**: Store directory lookups must **never** use long-lived in-memory caching.
* **Why**: When switching CRM tenants or when the merchant updates store addresses in App360, changes must be reflected immediately in WhatsApp without a server restart.
* **Implementation**: `app/mcp/domains/outlets.py` performs a live `GET /user/outlets` call on every query.

### B. Read-Only / Safe Frontend Policy
* **Rule**: All MCP discovery, outlet queries, banner lookups, and marketing calls behave strictly like a frontend client (`GET` requests only).
* **Why**: Prevents accidental data alteration or unauthorized modifications to merchant databases.

### C. WhatsApp Display Standards (Hard Constraints)
* **Interactive List Menus**: Maximum **10 rows total** across all sections. Exceeding 10 rows causes Meta WhatsApp to return error `#131009` and reject the menu.
* **Image & Menu Splitting**: When an advertisement or promo image accompanies an interactive menu, send the media bubble **first**, followed immediately by the interactive menu bubble.
* **Horizontal Carousel Cards**: Used for outlets and promotions. Limited to **3 cards maximum** to ensure fast rendering and clean mobile view.

### D. Security & Anti-Brute-Force Vault
* **Location**: `app/core/security_vault.py`
* **Rule**: Member PINs are protected using PBKDF2 HMAC-SHA256 with salted hashes. 3 consecutive failed attempts lock the action for 15 minutes.

---

## 4. How to Update or Add MCP Tools
Whenever an MCP tool is modified or a new domain is introduced:
1. Implement the domain function inside `app/mcp/domains/<domain_name>.py`.
2. Register the tool in `app/mcp/registry.py` and `app/mcp/consolidated_tools.py`.
3. If an endpoint is called on the CRM, define the endpoint path and response mapping in `config/crm/app360.yaml`.
4. Update **Section 2** of this file with the new tool's parameters and return types.
