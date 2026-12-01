# Universal AI Loyalty Gateway — MCP Spec

## 1. Host & Endpoints

Replace `<INTERNAL_HOST_URL>` with your internal server URL.

| Purpose | Method | Endpoint |
| :--- | :--- | :--- |
| **MCP Streamable HTTP** | `POST` | `<INTERNAL_HOST_URL>/mcp` |
| **MCP SSE Stream** | `GET` | `<INTERNAL_HOST_URL>/sse` |
| **MCP SSE Messages** | `POST` | `<INTERNAL_HOST_URL>/mcp/messages` |
| **Health Check** | `GET` | `<INTERNAL_HOST_URL>/health` |

---

## 2. Headers

- **Tenant ID:** `x-tenant-id: <tenant_id>` (or `?tenant_id=<tenant_id>`)
- **API Key:** `Authorization: Bearer <api_key>` or `x-api-key: <api_key>`

---

## 3. MCP Tools Reference

(`*` = required parameter)

| Tool Name | What It Does | Parameters |
| :--- | :--- | :--- |
| `member_get_profile` | Get member profile, tier, points, wallet balance, and QR code. | `user_id*` |
| `member_get_history` | Get member points history and purchase receipts. | `user_id*`, `type`, `limit`, `offset` |
| `member_manage_account` | Check registration status, get form fields, and register new members. | `action*`, `user_id`, `form_id`, `include`, `data` |
| `voucher_list_available` | List member's available vouchers and coupons. | `user_id*`, `status` |
| `voucher_claim_or_redeem` | Browse redeemable rewards, claim vouchers with points, or generate a cashier QR/barcode. | `user_id*`, `action*`, `voucher_or_campaign_id`, `password`, `pin`, `reward_amount`, `idempotency_key` |
| `loyalty_get_rules_and_tiers` | Get membership tier rules and stamp card progress. | `user_id` |
| `store_list_outlets` | Search store locations, hours, phone numbers, and map links. | `state_or_city`, `keyword` |
| `marketing_get_promos_and_faq` | Get active promotions, campaigns, and FAQs. | `category`, `campaign_id`, `limit` |
| `marketing_send_notification` | Send a notification to members via WhatsApp, In-App, Email, or SMS. | `title*`, `message*`, `user_id`, `channel`, `target` |
| `support_submit_ticket_or_feedback` | Submit customer feedback or support tickets and get a tracking ID. | `user_id*`, `topic*`, `message*` |
| `agent_get_skill_guide` | Get step-by-step agent guides for `redemption`, `registration`, or `cards`. | `skill*` |
| `form_handle_conversation` | Process single-message chat form submissions for registration or profile updates. | `user_phone*`, `form_type`, `user_input`, `action` |
