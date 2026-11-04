# Step-by-Step Guide: Connect n8n to Your Universal Loyalty MCP Gateway

This guide shows you how to connect **n8n's AI Agent Node** to your local or hosted MCP Gateway in less than 2 minutes.

---

## Architecture Overview

```
[ Customer Chat (WhatsApp / Web / Telegram) ]
                     │
                     ▼
             [ n8n AI Agent Node ]
             ├── Model: OpenAI (gpt-4o-mini)
             ├── Memory: Window Buffer Memory
             └── Tool: MCP Tool Node (SSE)
                     │  (Server-Sent Events: http://127.0.0.1:8000/sse)
                     ▼
     [ Universal Loyalty MCP Gateway ] (FastAPI Port 8000)
                     │
                     ▼
          [ Active Loyalty CRM ] (Oasis App360 / Shopify / etc.)
```

---

## Option A: One-Click Workflow Import (Easiest)

1. Open your **n8n dashboard** (e.g., `http://localhost:5678` or your Cloud n8n).
2. Click **Workflows** ➔ **Add Workflow** (top right).
3. Open the top-right menu `...` ➔ Click **"Import from File"** (or press `Ctrl + V`).
4. Select the file:  
   👉 [`Documentation/n8n_Universal_Loyalty_Agent.json`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20for%20Admin%20Dashboard/Documentation/n8n_Universal_Loyalty_Agent.json)
5. Connect your **OpenAI Credential** on the `OpenAI Chat Model` node.
6. Click **Chat** at the bottom right of the canvas to start testing!

---

## Option B: Manual Setup in n8n (5 Steps)

If you prefer building it manually in n8n:

### Step 1: Add the "When chat message received" Trigger
- In n8n, add a **Chat Trigger** (`@n8n/n8n-nodes-langchain.chatTrigger`).

### Step 2: Add the "AI Agent" Node
- Drag an **AI Agent** node (`@n8n/n8n-nodes-langchain.agent`).
- Connect the **Chat Trigger** to the **AI Agent** input.
- Paste this into the **System Message**:
```text
You are the Oasis AI Loyalty Concierge powered by the Universal Loyalty MCP Gateway.
You are currently serving Member Jimmy Wong Jia Cheng (Member CRM User ID: 11410).

Guidelines:
1. Format responses politely with clean Markdown (bullet points, bold text).
2. Validity is Lifetime (No Expiry). Earn rate is 1 pt per RM 1.00 spent. Cash rebate is 100 pts = RM 1.00.
3. Jimmy has a digital loyalty account without a physical card number. His referral code is 0A2BSK.
4. When the user asks about vouchers or redemptions, ALWAYS run 'manage_voucher_redemption' with action='quote' first to verify point requirements and eligibility.
5. If a security PIN is needed, inform the user that their 4-digit PIN is required.
6. For store locations, use 'lookup_outlets'. For campaigns and banners, use 'explore_offers_and_faq'.
```

### Step 3: Attach the Language Model & Memory
- Connect **OpenAI Chat Model** (`gpt-4o-mini` or `gpt-4o`, temperature: `0.2`) to the `Model` port of the AI Agent.
- Connect **Window Buffer Memory** to the `Memory` port (context window: 10).

### Step 4: Attach the "MCP Tool" Node
- Search for the node **"MCP Tool"** (or `@n8n/n8n-nodes-langchain.toolMcp`).
- Connect it to the `Tools` port of the AI Agent.
- Configure:
  - **Endpoint:** `http://127.0.0.1:8000/sse`  
    *(If n8n is running inside Docker on the same machine, use `http://host.docker.internal:8000/sse`)*
  - Transport: **SSE (Server-Sent Events)**

### Step 5: Test in n8n Chat
Click **"Open Chat"** in n8n and ask:
- *"What is my current points balance and cash rebate value?"*
  - The AI Agent will call `get_member_profile(user_id='11410')` via SSE and return Jimmy Wong's balance.
- *"Show me store locations in Kuala Lumpur"*
  - The AI Agent will call `lookup_outlets(state_or_city='Kuala Lumpur')`.
- *"Can I claim an Americano coffee voucher?"*
  - The AI Agent will call `manage_voucher_redemption(action='quote', voucher_or_campaign_id='1')`.
