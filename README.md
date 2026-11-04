# Headless Phone-First CRM & Conversational MCP AI Gateway

A production-grade **Model Context Protocol (MCP)** platform that enables conversational, zero-friction loyalty operations across **Telegram & WhatsApp**.

Customers can register, view real-time points, claim vouchers, and present cashier optical QR codes natively in chat without downloading mobile apps or visiting external websites, with hardware-grade 2FA security.

---

## 📌 Architecture Overview

```mermaid
flowchart TD
    subgraph "Customer Channels"
        TG["Telegram Bot (@headlessSignin_bot)"]
        WA["WhatsApp Cloud API / Twilio"]
    end

    subgraph "End-User Conversational MCP Agent"
        Bot["Telegram Controller (telegram_bot.py)"]
        Agent["MCP AI Agent Brain (mcp_agent.py)"]
        MCP_Tools["End-User MCP Tool Suite
        • mcp_get_points
        • mcp_list_vouchers
        • mcp_request_redeem_voucher
        • mcp_show_member_card
        • mcp_help_faq"]
    end

    subgraph "Secure Micro-Sheets (Telegram WebApps)"
        RegView["Minimalist Onboarding Sheet (register_webview.html)"]
        PinView["Masked PIN Keypad (pin_webview.html)"]
        CardView["VIP Pass & Cashier QR (member_card_webview.html)"]
        VoucherWallet["Interactive 9-Voucher Wallet (vouchers_webview.html)"]
    end

    subgraph "Backend Core & Live CRM"
        Gateway["FastAPI Gateway (server.py)"]
        SessionStore["Shared Persistent Store (session_store.py)"]
        CRMClient["Oasis App360 Client (crm_client.py)"]
        LiveCRM["Live Oasis CRM API (https://oasis.api.app360.my/client)"]
    end

    TG <--> Bot
    WA <--> Gateway
    Bot <--> Agent
    Agent <--> MCP_Tools
    MCP_Tools <--> CRMClient
    
    TG -.->|1-Tap Native Sheet| RegView
    TG -.->|Masked 4-Digit 2FA| PinView
    TG -.->|Optical Scanner Pass| CardView
    TG -.->|Browse & Redeem| VoucherWallet

    RegView & PinView -->|Secure POST| Gateway
    Gateway --> SessionStore
    SessionStore <--> Bot
    CRMClient <--> LiveCRM
```

---

## 🌟 Key Capabilities

### 1. Zero-App Conversational Loyalty (End-User MCP Tools)
Users chat naturally in plain English. The integrated LLM agent dynamically invokes matching MCP tools:
- **Check Balance**: *"How many points do I have right now?"* ➔ Invokes `mcp_get_points` to query live CRM balance.
- **Browse Coupons**: *"Show me my vouchers"* ➔ Invokes `mcp_list_vouchers` to list active and upcoming rewards.
- **Redeem Reward**: *"I want to claim my coffee voucher"* ➔ Invokes `mcp_request_redeem_voucher` and initiates PIN authorization.
- **Store Pass**: *"Show my card"* ➔ Invokes `mcp_show_member_card` to reveal the cashier optical QR pass.

### 2. High-Security Hardware 2FA & Masked Keypad
Prevents over-the-shoulder leaks and credential interception:
- **Zero Plaintext Leaks**: Sensitive 4-digit PINs are never typed into chat history.
- **Native Micro-Sheet**: Opens a lightweight, borderless numeric keypad (`[ ● ● ● ● ]`).
- **Button Invalidation & Replay Defense**: Setup buttons in chat history are permanently defused upon completion to prevent replay attacks.
- **Stolen Phone / Handover Defense**: Disallows unauthenticated resets; PIN modifications require verifying the existing PIN first.

### 3. Minimalist, Borderless Monochrome Design
All user-facing micro-sheets follow a clean, borderless design:
- Pure surface fills (`#fafafa` / `#f4f4f5`) with zero visible outlines.
- Deep neutral black buttons and text (`#0a0a0a`).
- Native mobile haptic feedback on touch.

### 4. Live CRM Integration (Oasis App360)
Directly synchronized with live production endpoints:
- `POST /client/register`: Real member account creation with mobile number indexing.
- `GET /client/search/user`: Real-time point balance, tier status, and card numbers.
- `GET /client/member/rewards/voucher`: Live customer voucher retrieval.

---

## 📂 Project Directory Structure

```
Work 3 - MCP for Admin Dashboard/
│
├── 📂 webviews/                    # Clean, borderless customer-facing micro-sheets
│   ├── register_webview.html       # 2-step onboarding: Profile + Password + PIN
│   ├── pin_webview.html            # Standalone masked 4-digit PIN keypad
│   ├── member_card_webview.html    # VIP pass with optical cashier QR code
│   └── vouchers_webview.html       # Interactive 9-voucher wallet with filters
│
├── 📂 Documentation/               # Architecture specs, whitepapers & plans
│   ├── IMPLEMENTATION_PLAN_V4_HEADLESS.md
│   └── Universal CRM Model Context Protocol (MCP) Gateway.pdf
│
├── 📂 scripts/                     # Maintenance utilities and update scripts
│   ├── update_paths.py
│   └── build_pdf.py
│
├── 📂 mcp_server/                  # Model Context Protocol server modules
│
├── 📄 server.py                    # Core FastAPI Gateway & WebApp host
├── 📄 telegram_bot.py              # Live Telegram Bot controller (@headlessSignin_bot)
├── 📄 mcp_agent.py                 # Conversational MCP AI Agent with OpenAI tool-calling
├── 📄 crm_client.py                # Live Oasis App360 CRM API client
├── 📄 session_store.py             # Shared persistent session state
├── 📄 openapi_mcp.py               # OpenAPI dynamic tool discovery engine
├── 📄 swagger.json                 # Oasis CRM OpenAPI specification
└── 📄 .env                         # API keys & configuration
```

---

## 🚀 Quickstart Guide

### 1. Prerequisites
- Python 3.10+
- Active Telegram Bot Token (configured via `@BotFather`)
- OpenAI API Key (for MCP tool routing)
- Oasis CRM API Key

### 2. Environment Configuration
Create or edit `.env`:
```env
CRM_NAME="Oasis App360"
CRM_BASE_URL="https://oasis.api.app360.my/client"
CRM_API_KEY="5012c3d895e6d7d9a9d4bdd387322c7ff2c24274"
OPENAI_API_KEY="your-openai-api-key"
TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
```

### 3. Run the Backend Gateway
```powershell
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```

### 4. Run the Telegram Bot
```powershell
python -u telegram_bot.py
```

### 5. Start Public Tunnel (Ngrok)
```powershell
ngrok http 8000
```

---

## 🔒 Security Architecture

| Vector | Threat | Mitigation |
| :--- | :--- | :--- |
| **Chat History Leak** | Plaintext PIN visible in chat backup | Replaced with native WebApp sheet; PIN submitted directly via encrypted POST. |
| **Replay / Tamper** | Attacker clicks old setup button | Message buttons are automatically defused and stripped after single use. |
| **Session Hijacking** | Device handover / stolen phone | Resetting without the active PIN is rejected by backend state checks. |
| **Brute Force** | Rapid PIN guessing | Dual-channel state gating locks verification on repeated incorrect attempts. |
