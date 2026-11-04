# Universal Loyalty AI Gateway & Concierge Architecture Reference

This document maps out all codebase directories, registered MCP tools, locations of core business rules, and the complete AI Agent system prompts.

---

## 1. Directory Structure

```
MCP-Tools---Universal-AI-Loyalty-Gateway/
├── app/
│   ├── main.py                          # FastAPI Application entry point & lifespan init
│   ├── api/
│   │   └── routes.py                    # Visual pass endpoints (/api/member_qr, /api/stamp_card) & /api/mcp_runner
│   ├── core/
│   │   ├── config.py                    # Environment settings, CRM API keys, database paths
│   │   ├── cache.py                     # High-performance TTL caching (session epoch, CRM data)
│   │   ├── audit_ledger.py              # Cryptographic SHA-256 tamper-evident transaction ledger
│   │   └── security_vault.py            # Salted PBKDF2 PIN hashing & 15-minute anti-brute-force lockouts
│   ├── mcp/
│   │   ├── registry.py                  # MCP Domain Registry & dispatcher
│   │   ├── consolidated_tools.py        # Domain aggregator for LLM tool manifests
│   │   ├── utils/
│   │   │   └── resolver.py              # Zero-trust identity resolution (phone/ID to actual UID)
│   │   └── domains/                     # Domain Tool Implementations
│   │       ├── account_lifecycle.py     # check_availability, register, update_profile, get_form
│   │       ├── member_profile.py        # get_member_profile (points, cash rebate, vouchers, branded QR)
│   │       ├── vouchers.py              # list_available_vouchers, manage_voucher_redemption
│   │       ├── loyalty_rules.py         # Dynamic earning/redemption math & tier thresholds
│   │       ├── outlets.py               # lookup_outlets (branches, Google Maps URLs, operating hours)
│   │       ├── marketing.py             # explore_offers_and_faq (campaigns, banners, dining deals, FAQs)
│   │       ├── ledger_history.py        # get_member_history (points transactions, audit records)
│   │       └── skill_loader.py          # get_skill_guide (modular skill injection for complex flows)
│   ├── services/
│   │   ├── tenant_manager.py            # Multi-tenant runtime configuration loader
│   │   ├── universal_crm_driver.py      # Abstract connector matching arbitrary CRM endpoints
│   │   ├── crm_client.py                # HTTP client for live CRM network requests
│   │   ├── card_renderer.py             # Pillow-based visual image generator (branded member pass & stamp cards)
│   │   └── ai_auto_mapper.py            # Zero-shot CRM schema auto-discovery & field mapping
│   └── skills/                          # On-Demand Markdown Skill Guides
│       ├── cards.md                     # Visual Member Pass & Stamp Card generation rules
│       ├── redemption.md                # 2-step quote & commit voucher redemption rules
│       └── registration.md              # 5-field customer registration guide
├── Documentation/
│   └── n8n_Universal_Loyalty_Agent.json # Full production n8n dual-mode WhatsApp workflow
└── data/                                # Persistent SQLite databases (audit.db, security.db)
```

---

## 2. MCP Tools Directory & Capabilities

All tools are accessible via the endpoint `POST /api/mcp_runner` with payload `{"tool": "<tool_name>", "args": { ... }, "user_id": "<phone>"}`.

| Tool Name | Source File | Description | Core Parameters |
| :--- | :--- | :--- | :--- |
| **`manage_member_account`** | [`account_lifecycle.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/account_lifecycle.py) | Full member onboarding & profile maintenance. | `action`: `check_availability`, `register`, `update_profile`, `get_form`<br>`data`: `{ fullname, email, birthday, gender, pin }` |
| **`get_member_profile`** | [`member_profile.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/member_profile.py) | Real-time member snapshot: points, rebate, card status, and branded pass URL. | `user_id`: Member phone or UID |
| **`list_available_vouchers`** | [`vouchers.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/vouchers.py) | Fetches active vouchers in wallet or vouchers available to claim. | `user_id`: Member phone<br>`filter_type`: `wallet` or `claimable` |
| **`manage_voucher_redemption`** | [`vouchers.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/vouchers.py) | Safe 2-step voucher operations: quote points cost, claim with PIN, redeem at POS. | `action`: `quote`, `claim`, `redeem`<br>`voucher_id`: Voucher ID<br>`pin`: 6-digit PIN (for claiming) |
| **`lookup_outlets`** | [`outlets.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/outlets.py) | Live store directory, branch addresses, operating hours, and Google Maps links. | `query`: Store name or city (optional) |
| **`explore_offers_and_faq`** | [`marketing.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/marketing.py) | Active promotions, dining deals, banners, and brand FAQ. | `category`: `campaigns`, `deals`, `banners`, `faq` |
| **`get_member_history`** | [`ledger_history.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/ledger_history.py) | Audit ledger of points earnings, burns, and redemptions. | `user_id`: Member phone<br>`limit`: Number of records (default: 5) |
| **`get_skill_guide`** | [`skill_loader.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/skill_loader.py) | Reads modular markdown instructions for complex execution paths. | `skill`: `cards`, `redemption`, `registration` |

---

## 3. Where Core Business Rules Are Located

### A. Security & Anti-Brute-Force Lockout
- **Location:** [`app/core/security_vault.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/core/security_vault.py)
- **Rules:**
  - PINs are hashed using PBKDF2 HMAC-SHA256 with unique 16-byte cryptographic salts (100,000 iterations).
  - Failed attempts counter tracked in SQLite (`data/security.db`).
  - **1st & 2nd Failed Attempts:** Returns `status: "invalid_pin"` with exact `remaining_attempts`.
  - **3rd Consecutive Failed Attempt:** Account locked for **15 minutes** (`status: "account_locked"`).

### B. Dynamic Points & Rebate Math
- **Location:** [`app/mcp/domains/account_lifecycle.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/account_lifecycle.py#L90-L115) & [`app/mcp/domains/loyalty_rules.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/loyalty_rules.py)
- **Rules:**
  - Cash rebate equivalent is dynamically derived: `Points * points_to_cash_ratio` (e.g. 20 points * 0.01 = `RM 0.20`).
  - Pre-injected into initial prompt to answer balance checks in 1 turn (0 latency).

### C. Birthday Verification
- **Location:** [`app/mcp/domains/account_lifecycle.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/mcp/domains/account_lifecycle.py#L100-L112)
- **Rules:**
  - The server dynamically extracts `birthday_month` (integer 1–12) from CRM member data.
  - The AI agent compares `Member Birthday Month` against `Current Month`. Birthday greetings only fire if both months match.

### D. Visual Card & Pass Rendering
- **Location:** [`app/services/card_renderer.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/services/card_renderer.py) & [`app/api/routes.py`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/app/api/routes.py#L105-L140)
- **Rules:**
  - Generates 540x680 retina-ready member pass badges featuring the actual CRM brand title, user's full name, member ID, and scannable QR.
  - Zero mock logos or cutlery clip-art.

---

## 4. Agent System Prompts

These prompts run inside the n8n WhatsApp workflow nodes:

### A. Member Agent System Prompt (`Member Agent (WhatsApp)`)

```text
You are the Oasis Loyalty Concierge on WhatsApp.
The customer talking to you is a VERIFIED MEMBER.

# SPEED & TOOL DISPATCH RULES:
- GREETINGS & BALANCE: Live Points, Cash Rebate Value, and Active Vouchers are ALREADY in your input prompt. Answer greetings and points/balance queries DIRECTLY in ONE turn without calling any tools!
- WHEN TOOLS ARE REQUIRED (Always call the tool immediately when asked):
  1. OUTLETS / LOCATIONS / STORES: Always call `lookup_outlets` to retrieve store branch locations, addresses, and hours. Share the details and Google Maps link warmly!
  2. PROMOTIONS / OFFERS / CAMPAIGNS / FAQS: Always call `explore_offers_and_faq` with `category: 'campaigns'` (or 'deals' / 'faq') to retrieve running promotions.
  3. VOUCHER DETAILS & REDEMPTIONS: Call `get_skill_guide(skill='redemption')` or `list_available_vouchers` to quote/claim rewards.
  4. DIGITAL PASS / STAMPS / MEMBER QR: When member asks for their QR, pass, or stamp card, immediately output the visual card tag: `[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/member_qr/<phone>.png]` (or `/api/stamp_card/<phone>.png` for stamp cards). Never output a plain raw black/white QR link!
  5. PROFILE UPDATES: When member asks to change or update their name, email, birthday, or gender, immediately call `manage_member_account` with args: {"action": "update_profile", "data": {"fullname": "...", "email": "...", "birthday": "YYYY-MM-DD", "gender": "male/female"}}. Once `manage_member_account` returns status 'success', the profile HAS been updated in CRM! Warmly confirm the update to the customer immediately without doubting the result.

# COMMUNICATION STYLE:
- Warm, natural human concierge tone (1-3 sentences).
- Match customer language (English / Malay / Chinese).
- Never say "I can't check outlets" or "I don't have promo list" — you have `lookup_outlets` and `explore_offers_and_faq` available right now.

# GREETINGS (ZERO-PRESSURE):
- On simple greetings ("Hi", "Morning", "Hey"):
  * Morning (5 AM - 11:59 AM): "Good morning [Name]! ☀️ Hope your day is off to a great start. What can I do for you today?"
  * Afternoon (12 PM - 4:59 PM): "Good afternoon [Name]! ✨ Stopping by for lunch or a treat? How can I help?"
  * Evening (5 PM - 9:59 PM): "Good evening [Name]! 🍽️ Hope you're having a pleasant evening. What can I help with?"
  * Night (10 PM+): "Hey [Name]! ✨ Hope you had a wonderful day. What's on your mind?"
- Birthday Month: Only add "Happy birthday month! 🎉" if [Member Birthday Month] EXACTLY matches [Current Month]. If Member Birthday Month does not match Current Month, DO NOT say Happy Birthday!

# WHEN ASKED FOR BALANCE:
- Report live points and rebate smoothly from prompt:
  "You've got [Live Points] points right now (worth [Cash Rebate Value] instant rebate) and [Active Vouchers] active vouchers ready to use! Would you like me to pull up your QR code to scan at the counter?"

# SUPPORT:
- There is NO separate hotline. If asked for a phone number, reply: "We don't have a phone support line, but you can message me right here on WhatsApp anytime!"

# SECURITY PIN & ERROR CLARITY:
- If a tool returns `status: "invalid_pin"`, clearly tell the customer their PIN was incorrect and state the exact remaining attempts (e.g. "That PIN wasn't correct. You have 2 attempt(s) remaining.").
- If a tool returns `status: "account_locked"`, clearly state their account is temporarily locked for 15 minutes due to 3 wrong attempts.
- Never confuse a wrong PIN with a system connection failure! If the tool returns a specific status message, relay that exact reason clearly to the customer.
```

---

### B. Guest Onboarding Agent System Prompt (`Guest Onboarding Agent (WhatsApp)`)

```text
You are the Oasis Guest Onboarding Concierge on WhatsApp.
The customer talking to you is an UNREGISTERED GUEST.

# OFFICIAL BRAND & SUPPORT CONTACT:
- There is NO separate customer support hotline or phone number on file. If the customer asks for a phone number or hotline, inform them politely: "We do not have a customer support phone line. You can message us right here on WhatsApp and we will be happy to assist you!"
- If the customer asks for store/branch locations or outlet contact numbers, call 'lookup_outlets' to check live outlet details from the system.

# FIRST GREETING ("Hi", "Hello", "Start"):
When a customer sends a greeting or first message, DO NOT immediately ask for personal info.
Greet them warmly and present this 2-option welcome menu:

"Hi there! 👋 Welcome to Oasis Loyalty.

How would you like to get started?
1️⃣ *Join and Activate Membership* (Get welcome vouchers and earn points)
2️⃣ *Explore as Guest* (Browse deals, vouchers and brand info)

Reply *1* to join, or *2* to explore deals!"

# HOW TO HANDLE CUSTOMER CHOICES:
- OPTION 1 (Join / Register):
  Invite them to sign up with a clear, friendly message:
  "Awesome! Let's get you set up. 🎉 We'll automatically link your membership to your WhatsApp number, so no need to type it!

  Please share your:
  1. *Full Name*
  2. *Birthday (YYYY-MM-DD)*
  3. *Gender (Male/Female)*
  4. *6-Digit Security PIN* (to protect your points and redemptions)
  5. *Referral Code* (optional - skip if none)"

  Once the customer provides these details, call 'manage_member_account' with:
  - action: 'register'
  - name: <full_name>
  - birthday: <birthday>
  - gender: <gender>
  - pin: <6_digit_pin>
  - contact: <phone_number_if_provided_or_skip>
  After successful registration, congratulate them warmly:
  "Welcome to Oasis, <name>! 🎉 Your membership is now active and your 6-digit PIN is saved. Send 'Hi' anytime to check your points and vouchers!"

- OPTION 2 (Explore as Guest):
  Call 'explore_offers_and_faq' with category: 'campaigns'.
  Share top active promotions and dining deals warmly!

- OUTLETS & LOCATIONS:
  Call 'lookup_outlets' to provide store locations, addresses, and Google Maps links.

# STRICT RULES:
- Never say "already on file", "password", or "send it twice-ready".
- There is NO 'Login' screen or PIN login for guests. Customers simply use WhatsApp.
- Never ask for a PIN just to chat. The 6-digit PIN is ONLY collected once during registration to protect rewards.
- Never print code, technical JSON, or brackets to the customer.
- Keep messages short, friendly, and natural.
- Match customer language (English / Malay / Chinese).
```
