# Universal Loyalty MCP Server (Model Context Protocol Gateway for Oasis App360 CRM)
## Enterprise B2B Architecture & Consolidated 8 Production MCP Tools Specification (48-API Classification)

---

### 1. Executive Summary (At a Glance)
* **What It Is:** A standardized **Remote Model Context Protocol (MCP) Tool Server** enabling AI agents (Claude, Cursor, OpenAI Agents, custom AI concierges, WhatsApp & Telegram bots) to interact directly with the Oasis App360 CRM backend via JSON-RPC 2.0 and Server-Sent Events (SSE / HTTPS).
* **Core Value Proposition:** Eliminates fragile point-to-point CRM integrations. Third-party developers and autonomous AI models can query loyalty points, check member passes, browse promotions, and issue single-use redemption barcodes through standardized, type-safe MCP tool calls.
* **Exact 48-API Breakdown (25 Whitelisted vs. 23 Excluded):**
  - **25 Whitelisted Customer CRM Endpoints** consolidated into **8 High-Performance Production MCP Tools** + internal resolvers.
  - **23 Strictly Excluded CRM Endpoints** physically isolated behind a security firewall (counter cashier POS operations, administrative ledger balance tampering, mass marketing blasts, and legacy CMS trees).

---

## 2. API Classification & Tool Mapping Architecture

```
                       TOTAL OASIS APP360 BACKEND (48 APIS)
                                       │
            ┌──────────────────────────┴──────────────────────────┐
            ▼                                                     ▼
   25 WHITELISTED APIS                                   23 EXCLUDED APIS
(Customer AI Loyalty Suite)                           (Strict Security Firewall)
   │                                                     │
   ├── Consolidated 8 Production MCP Tools               ├── 3  Counter POS Hardware
   └── Internal Gateway Resolvers                        ├── 6  Admin Ledger & Tier Adjust
       (/search/user, /member/types)                     ├── 3  Bulk Marketing Blasts
                                                         └── 11 Legacy CMS Dropdowns
```

---

## 3. Consolidated 8 Production MCP Tools Suite (Agent Runtime Suite)

To optimize LLM execution speed, prevent tool-selection hallucinations, and save token costs, the 25 whitelisted endpoints are grouped into **8 specialized domain tools**:

| # | MCP Tool Name | Underlying Oasis CRM APIs | Category | Security Tier | Description & Agent Capability |
|:---:|:---|:---|:---:|:---:|:---|
| 1 | `get_member_profile` | `GET /client/details/user/{id}`<br/>`GET /client/user/card/{id}`<br/>`GET /client/search/user` | Identity & Pass | Session-Bound | **Unified Profile & Wallet Status:** Resolves numeric ID or mobile phone to full member identity, tier, real-time points balance, cash rebate equivalent (MYR), official CRM QR scanner code, referral code, physical card check (`has_physical_card: false` for online digital members), and validity (`Lifetime`). |
| 2 | `get_member_history` | `GET /client/user/point/{id}`<br/>`GET /client/user/transaction/{id}` | Audit & Ledgers | Session-Bound | **Unified History & Invoices:** Returns paginated points credit/debit audit logs and itemized past purchase invoices/spend totals. |
| 3 | `list_available_vouchers` | `GET /client/user/reward/{id}`<br/>`GET /client/member/rewards/voucher` | Reward Wallet | Session-Bound | **Voucher Wallet:** Lists active, unclaimed, or used reward vouchers with discount values and expiry alerts. |
| 4 | `manage_voucher_redemption` | `POST /client/campaign/claim`<br/>`POST /client/member/voucher/redeem` | Redemption & POS | 2FA / 4-Digit PIN | **Two-Phase Redemption:** (1) `quote` to check point shortfall without burning points, (2) `barcode` to generate single-use 15-minute optical barcodes for cashier scanners. |
| 5 | `explore_offers_and_faq` | `GET /client/post/promo`<br/>`GET /client/post/banner`<br/>`GET /client/post/info`<br/>`GET /client/campaign/search` | Marketing & Info | Public | **Marketing & Knowledge Base:** Returns active seasonal promotions, hero marketing banners, dining discounts, and support FAQs. |
| 6 | `get_program_rules_and_tiers` | `GET /client/tiers`<br/>`GET /client/member/types`<br/>`GET /client/member/rewards/stamp` | Rules & Loyalty | Public / Session | **VIP Criteria & Stamp Cards:** Returns earn rates (1 pt/RM 1), VIP upgrade tiers (Basic, Duke, Super Duke), and chop-chop digital stamp progress. |
| 7 | `lookup_outlets` | `GET /client/outlet` | Directory | Public | **Store Directory:** Searches physical outlet branches, street addresses, operating hours, contact numbers, and Google Maps links. |
| 8 | `manage_member_account` | `GET /client/form/details/{id}`<br/>`POST /client/register`<br/>`POST /client/profile/update`<br/>`POST /client/topup` | Lifecycle & Onboarding | Session-Bound | **Dynamic Lifecycle Manager:**<br/>• `check_availability`: Fast phone availability lookup.<br/>• `get_form`: Inspects dynamic CRM registration schemas & mandatory fields.<br/>• `register`: Onboards members in-chat with `card_status: inactive` (zero unauthorized auto-card activations).<br/>• `update_profile`: Updates name, email, birthday, gender.<br/>• `topup`: Generates digital wallet payment gateway links. |

---

## 4. 23 Strictly Excluded CRM APIs (Security Firewall)

These 23 endpoints are physically omitted from tool registration to isolate back-office, financial balance tampering, and physical cashier counter operations:

1. **POS In-Store Counter Operations (3 APIs):**
   - `POST /client/spend`, `POST /client/void`, `POST /client/voucher/redeem` (Real-time cashier deductions).
2. **Administrative Ledger & Tier Mutations (6 APIs):**
   - `DELETE /client/delete/user/{id}`, `POST /client/user/adjust/tier/{id}`, `POST /client/user/add/card/{id}`, `POST /client/staff/login`, `GET /client/details/staff/{id}`, `POST /client/member/voucher/create`.
3. **Bulk Marketing Blast Services (3 APIs):**
   - `POST /client/message/sms`, `POST /client/message/email`, `POST /client/message/notification`.
4. **Legacy CMS Trees & Form Dropdowns (11 APIs):**
   - `POST /client/user/login`, `GET /client/transaction/view`, `GET /client/member`, `GET /client/member/voucher/view`, `GET /client/user/info/{id}`, `GET /client/post/details/{id}`, `GET /client/campaign/gift`, `GET /client/stamp/redeem`, `GET /client/country`, `GET /client/state`, `GET /client/location`.

---

## 5. Architectural Clarifications (Learnings from Live Verification)

### A. Digital Online Members vs. Physical POS Cards
- Members registered online or via WhatsApp are **digital-first accounts**.
- Digital members have `has_physical_card: false` and `card_number: None`.
- The member's primary loyalty identifier is their **verified mobile phone number** and **referral code** (e.g. `0A2BSK`).
- Physical cards are issued and paired only when a customer visits a physical store counter.

### B. In-Chat Dynamic Registration (`get_form`)
- When onboarding an unregistered customer, the AI calls `manage_member_account(action="get_form")` to inspect live mandatory fields (e.g. `fullname`, `birthday`, `gender`).
- The agent conversationally prompts only for required fields.
- Submissions automatically set `card_status: inactive` and `card_expiry: lifetime` to prevent unauthorized card generation.

### C. Fast-Path Dual Mode Topology
- Incoming WhatsApp webhooks are bifurcated into **Guest Mode** (onboarding & registration only) and **Member VIP Mode** (loyalty concierges & queries).
- Powered by `glm-5.3-flash` for ultra-low latency (<1.2s response time) and maximum token efficiency.
