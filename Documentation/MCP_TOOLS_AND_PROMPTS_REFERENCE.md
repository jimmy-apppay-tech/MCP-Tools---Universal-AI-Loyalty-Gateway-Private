# Universal AI Loyalty Gateway & MCP Tools Reference Architecture

> **Master Reference Document**: Any changes, updates, or integrations with MCP tools, API endpoints, CRM drivers, or the n8n AI Concierge must refer to this document as the single source of truth.

---

## 1. System Architecture & Directory Structure

```text
MCP-Tools---Universal-AI-Loyalty-Gateway/
├── app/
│   ├── main.py                          # FastAPI app entry point, lifespan lifecycle & routers
│   ├── api/
│   │   └── routes.py                    # JSON-RPC (/mcp), SSE (/sse), /api/mcp_runner, Card rendering & Auth
│   ├── core/
│   │   ├── config.py                    # App settings, environment vars, CRM credentials & base URLs
│   │   ├── cache.py                     # Memory cache manager (used for transient security, zero cache on live outlets)
│   │   ├── audit_ledger.py              # Cryptographic SHA-256 tamper-evident transaction ledger
│   │   └── security_vault.py            # Salted PBKDF2 PIN hashing & 15-minute anti-brute-force lockouts
│   ├── mcp/
│   │   ├── registry.py                  # Central MCP Tool Registry (12 enterprise tools with dual naming dispatch)
│   │   ├── consolidated_tools.py        # Domain aggregator for LLM tool manifests
│   │   ├── tools.py                     # Tool schemas for JSON-RPC 2.0 /mcp and SSE transports
│   │   ├── utils/
│   │   │   └── resolver.py              # Zero-trust identity resolution (phone/ID to canonical UID)
│   │   └── domains/                     # Domain Tool Implementations (12 Modular Domains)
│   │       ├── member_profile.py        # member_get_profile: Points, rebate, tier, dynamic visual pass badge
│   │       ├── ledger_history.py        # member_get_history: Points audit ledger & purchase spend receipts
│   │       ├── vouchers.py              # voucher_list_available & voucher_claim_or_redeem: 2-step PIN redemption
│   │       ├── marketing.py             # marketing_get_promos_and_faq & marketing_send_notification: Live promos, campaigns, banners
│   │       ├── loyalty_rules.py         # loyalty_get_rules_and_tiers: Dynamic earning/redemption math & stamp cards
│   │       ├── outlets.py               # store_list_outlets: 100% LIVE fetch, Google Maps links, operating hours
│   │       ├── account_lifecycle.py     # member_manage_account: Check availability, register, update profile, dynamic CRM forms
│   │       ├── skill_loader.py          # agent_get_skill_guide: Modular execution guidelines ('redemption', 'registration', 'cards')
│   │       ├── support.py               # support_submit_ticket_or_feedback: Customer tickets, feedback, support routing
│   │       └── forms.py                 # form_handle_conversation: Natural-language single-reply multi-field forms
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

## 2. Enterprise MCP Tools Directory & Tool Dispatch

The Gateway provides **12 core enterprise tools**. The registry (`app/mcp/registry.py`) implements a **Dual Naming Dispatcher**:
- **Standard Enterprise Schema**: `[domain]_[action]` (Recommended for modern agents).
- **Legacy Backward-Compatible Schema**: Original legacy action names for existing n8n workflows and integrations.

Both formats are 100% interoperable when calling `POST /api/mcp_runner` or using standard MCP JSON-RPC (`POST /mcp` or SSE `/sse`).

### MCP Runner Request Format (`POST /api/mcp_runner`)
```json
{
  "tool": "member_get_profile",
  "args": {
    "user_id": "601130516004"
  },
  "user_id": "601130516004"
}
```

### Complete 12 Enterprise Tools Table

| # | Standard Enterprise Name | Legacy / Backward-Compatible Name | Domain File | Core Parameters | Capabilities & Return Value |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | **`member_get_profile`** | `get_member_profile` | [`member_profile.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/member_profile.py) | • `user_id` (required): Mobile phone, UID, or referral code | Returns full member profile, loyalty tier, points balance, cash wallet balance, member status, and direct URLs for rolling visual QR badge (`/api/v2/member_qr/...png`). |
| **2** | **`member_get_history`** | `get_member_history` | [`ledger_history.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/ledger_history.py) | • `user_id` (required)<br>• `type`: `'points'` (default) or `'spend'`<br>• `limit`: Record count (default 5) | Audit trail of points transactions (earned, spent, expired) or purchase receipts & invoices from CRM. |
| **3** | **`voucher_list_available`** | `list_available_vouchers` | [`vouchers.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/vouchers.py) | • `user_id` (required)<br>• `status`: `'active'`, `'used'`, or `'all'` | Lists vouchers in member's wallet including discount value, title, voucher code, expiry date, reward ID, and dynamic voucher photo card link (`/api/v2/voucher_photo/...png`). |
| **4** | **`voucher_claim_or_redeem`** | `manage_voucher_redemption` | [`vouchers.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/vouchers.py) | • `user_id` (required)<br>• `action` (required): `'quote'`, `'claim'`, `'set_pin'`, `'check_pin_status'`, `'barcode'`<br>• `voucher_or_campaign_id`<br>• `pin`: 4 or 6-digit security PIN<br>• `reward_amount`<br>• `idempotency_key` | Secure 2-step voucher operations: pre-check point eligibility, enforce security PIN, claim reward, and generate merchant POS scanner barcodes with dynamic anti-fraud validation. |
| **5** | **`marketing_get_promos_and_faq`** | `explore_offers_and_faq` | [`marketing.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/marketing.py) | • `category`: `'all'`, `'campaigns'`, `'promotions'`, `'banners'`, `'deals'`, `'faq'`<br>• `campaign_id`<br>• `limit` | Public brand discovery for members and guests. Fetches live campaigns, monthly promotions, published marketing hero banners (with full CDN image URLs), and brand FAQs. |
| **6** | **`marketing_send_notification`** | — | [`marketing.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/marketing.py) | • `user_id`<br>• `title` (required)<br>• `message` (required)<br>• `channel`, `target` | Sends outbound transactional notifications or promotional alerts to members via supported CRM messaging channels. |
| **7** | **`loyalty_get_rules_and_tiers`** | `get_program_rules_and_tiers` | [`loyalty_rules.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/loyalty_rules.py) | • `user_id` (optional): To return personalized stamp card progress | Official membership tier thresholds, points earning rate, redemption ratio, expiry policy, and stamp card URL (`/api/v2/stamp_card/...png`). |
| **8** | **`store_list_outlets`** | `lookup_outlets` | [`outlets.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/outlets.py) | • `state_or_city`: e.g. `'Selangor'`, `'Puchong'`<br>• `keyword`: Mall or outlet name | **100% Live Fetch (Zero Cache)**: Searches physical brand outlets, opening hours, contact numbers, and clean Google Maps directions links. Returns up to 3 cards for WhatsApp carousels. |
| **9** | **`member_manage_account`** | `manage_member_account` | [`account_lifecycle.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/account_lifecycle.py) | • `action` (required): `'check_availability'`, `'register'`, `'update_profile'`, `'get_form'`<br>• `user_id`<br>• `form_id`<br>• `data` | Handles entire customer onboarding lifecycle: checks if phone/email is registered, fetches dynamic registration schema, registers new members, or updates existing profiles. |
| **10** | **`agent_get_skill_guide`** | `get_skill_guide` | [`skill_loader.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/skill_loader.py) | • `skill` (required): `'redemption'`, `'registration'`, `'cards'` | Loads step-by-step business rules and behavioral playbooks into LLM context for complex conversational flows. |
| **11** | **`support_submit_ticket_or_feedback`** | `submit_feedback` | [`support.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/support.py) | • `user_id` (required)<br>• `topic` (required)<br>• `message` (required) | Records customer complaints, inquiries, feedback, or restricted account change requests (such as birthday modifications) into the CRM ledger. |
| **12** | **`form_handle_conversation`** | `handle_dynamic_form` | [`forms.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/forms.py) | • `user_phone` (required)<br>• `form_type`: `'register'` or `'edit_profile'`<br>• `user_input`: Natural language response<br>• `action`: `'get_template'` or `'submit'` | All-in-one conversational form parser. Allows members to answer registration or profile update questions in a single conversational message, extracting all required fields automatically. |

---

## 3. Visual Media & Dynamic Card Endpoints

The Gateway includes a high-performance visual image rendering engine (Pillow + QR Matrix generation) that outputs ready-to-display cards for WhatsApp, web, and mobile wallets.

All media endpoints support optional cache-busting version strings (e.g. `{user_id}_{version}.png`) and resolve identities automatically.

| Endpoint | Method | Description | Content & Anti-Fraud Features |
| :--- | :---: | :--- | :--- |
| **`/api/v2/member_qr/{user_id}.png`**<br>`/api/member_qr/{user_id}.png` | `GET`, `HEAD` | **Dynamic Member Pass QR Badge** | High-resolution visual badge showing member name, tier badge, UID, and dynamic rolling QR code scanned by POS cashiers. |
| **`/api/v2/member_qr/{user_id}/prefetch`** | `GET`, `POST` | **QR Pass Prefetch Warm-up** | Pre-renders and caches member QR badge in memory for sub-millisecond response during WhatsApp interactive menu taps. |
| **`/api/v2/voucher_photo/{voucher_id}.png`**<br>`/api/v2/voucher_pass/{voucher_id}.png` | `GET`, `HEAD` | **Dynamic Voucher Photo Card** | Branded voucher pass with high-contrast QR code, title, terms, expiry date, reward ID, and authentic rolling scanner token. |
| **`/api/v2/stamp_card/{user_id}.png`**<br>`/api/stamp_card/{user_id}.png` | `GET`, `HEAD` | **Visual Stamp Loyalty Card** | Renders loyalty stamp cards with filled/unfilled stamp slots, reward milestones, and member progress. |
| **`/api/wallet/google/{user_id}`** | `GET` | **Google Wallet Pass** | Generates official Google Wallet `.pkpass` / JWT deep link for 1-click addition to mobile wallets. |

### Dynamic POS Scanner QR Token Formula
When merchant scanners read voucher or member QR codes (`https://qrc.tf/r/...` or POS scanner API), the dynamic token signature is computed using the official client algorithm:
```python
# Formula: SHA256(encodeURIComponent(member_secret + reward_hash) + timestamp)[:6]
timestamp = int(time.time())
combined = f"{quote(member_secret + reward_hash, safe='')}{timestamp}"
signature = hashlib.sha256(combined.encode("utf-8")).hexdigest()[:6]
qr_token = f"{timestamp}{signature}"  # 16-character dynamic rolling token
```
This guarantees 100% compatibility with official App360 / Oasis merchant scanner terminals without generating "QR Token Invalid" errors.

---

## 4. Identity Resolution, Debounce & Security Architecture

### A. Zero-Trust Identity Resolver (`resolver.py`)
- Callers may pass phone numbers in any international format (`+601130516004`, `601130516004`, `01130516004`), referral codes, or internal CRM UIDs.
- The resolver inspects tenant cache and live CRM `/user/all` records to resolve the user to a canonical `crm_uid` and normalized phone number before making downstream requests.

### B. Inbound Message Debouncing (`/api/v2/chat/debounce`)
- When WhatsApp users send multiple rapid-fire messages within 2.5 seconds, the `/api/v2/chat/debounce` endpoint buffers the messages and returns a concatenated prompt, preventing duplicate agent executions and race conditions.

### C. Security & Anti-Brute-Force Vault (`security_vault.py`)
- **Endpoints**: `POST /api/v2/security/set_pin`, `POST /api/v2/security/verify_pin`, `POST /api/v2/security/verify_password`.
- **Encryption**: Member PINs are protected using PBKDF2 HMAC-SHA256 with cryptographically random per-user salts.
- **Rate-Limiting**: 3 consecutive failed attempts trigger an automatic 15-minute lockout to prevent brute-force attacks.

---

## 5. WhatsApp & n8n Conversational Standards (Hard Constraints)

When configuring the n8n AI Concierge or any WhatsApp bot workflow, the following presentation rules are **mandatory**:

1. **Interactive List Menus (Max 10 Rows)**:
   - Meta WhatsApp Cloud API strictly rejects interactive list messages containing more than **10 rows total** across all sections with error `#131009`.
   - Never generate more than 10 rows per interactive menu.

2. **Image & Menu Splitting (Media First, Menu Second)**:
   - When presenting vouchers, member cards, or banners alongside an interactive menu, the workflow must send the **Media message first**, immediately followed by the **Interactive List/Button message**. Never attach buttons directly to oversized images.

3. **Horizontal Carousel Cards (Max 3 Cards)**:
   - Outlet searches (`store_list_outlets`) and promotional features must return at most **3 cards** to prevent mobile UI clutter and ensure immediate delivery.

4. **Zero-Cache Policy on Outlets**:
   - `store_list_outlets` must always perform live CRM lookups (`GET /user/outlets`). Outlet addresses and operational statuses must never be stored in long-lived memory cache.

---

## 6. How to Extend or Add New MCP Tools

Whenever a new MCP tool is created:
1. Implement the execution function in `app/mcp/domains/<domain_name>.py`.
2. Define the JSON schema in the domain file (e.g. `SCHEMA`).
3. Register the schema in `app/mcp/registry.py` under `CONSOLIDATED_TOOL_SCHEMAS`.
4. Add both standard (`[domain]_[action]`) and legacy aliases to `TOOL_DISPATCH_MAP` in `app/mcp/registry.py`.
5. If calling an App360/CRM endpoint, map the endpoint path and response transformation in `config/crm/app360.yaml`.
6. Update **Section 2** of this master reference document.
