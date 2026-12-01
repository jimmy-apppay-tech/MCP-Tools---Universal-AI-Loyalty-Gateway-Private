# Loyalty Gateway MCP Spec

**Repo:** https://github.com/jimmy-apppay-tech/MCP-Tools---Universal-AI-Loyalty-Gateway-Private

## Endpoints

| Purpose | Method | Endpoint |
| :--- | :--- | :--- |
| MCP HTTP | `POST` | `https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/mcp` |
| MCP SSE | `GET` | `https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/sse` |
| MCP SSE Messages | `POST` | `https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/mcp/messages` |
| Health Check | `GET` | `https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/health` |

## Headers

- `x-tenant-id: <tenant_id>` (or `?tenant_id=<tenant_id>`)
- `Authorization: Bearer bearer_token_mcptools` or `x-api-key: bearer_token_mcptools`

## Tools

All tools are called via `POST /mcp` (`method: "tools/call"`).  
`*` = required · `user_id` accepts a **user ID, phone number, or referral code**.

| Tool Name | What It Does | Parameters | Output |
| :--- | :--- | :--- | :--- |
| `member_get_profile` | Get member profile, tier, points, wallet balance, and QR code. | `user_id*` | `user_id`, `fullname`, `membership_tier`, `point_balance`, `wallet_stored_cash`, `active_vouchers[]`, `qr_scanner_token` |
| `member_get_history` | Get member points history and purchase receipts. | `user_id*`, `type`, `limit`, `offset` | `user_id`, `point_history[]`, `transactions[]` |
| `member_manage_account` | Check registration status, get form fields, and register new members. | `action*`, `user_id`, `form_id`, `include`, `data` | `status`, `user_id`, `form_schema`, `message` |
| `voucher_list_available` | List member's available vouchers and coupons. | `user_id*`, `status` | `user_id`, `count`, `vouchers[]` (`id`, `title`, `code`, `expires_at`) |
| `voucher_claim_or_redeem` | Browse rewards, claim vouchers with points, or generate a cashier QR/barcode. | `user_id*`, `action*`, `voucher_or_campaign_id`, `password`, `pin`, `reward_amount`, `idempotency_key` | `status`, `rewards[]`, `barcode`, `cashier_redemption_code` |
| `loyalty_get_rules_and_tiers` | Get membership tier rules and stamp card progress. | `user_id` | `tiers[]`, `earn_rate`, `stamp_card` (`current_stamps`, `target_stamps`) |
| `store_list_outlets` | Search store locations, hours, phone numbers, and map links. | `state_or_city`, `keyword` | `total_outlets_found`, `outlets[]` (`outlet_name`, `address`, `operating_hours`, `google_maps_url`) |
| `marketing_get_promos_and_faq` | Get active promotions, campaigns, and FAQs. | `category`, `campaign_id`, `limit` | `promotions[]`, `campaigns[]`, `banners[]`, `faqs[]` |
| `marketing_send_notification` | Send a notification to members via WhatsApp, In-App, Email, or SMS. | `title*`, `message*`, `user_id`, `channel`, `target` | `status`, `message` |
| `support_submit_ticket_or_feedback` | Submit customer feedback or support tickets and get a tracking ID. | `user_id*`, `topic*`, `message*` | `status`, `ticket_id`, `feedback_url` |
| `agent_get_skill_guide` | Get step-by-step guides for `redemption`, `registration`, or `cards`. | `skill*` | `skill`, `guide` |
| `form_handle_conversation` | Handle single-message chat form submissions for registration or profile updates. | `user_phone*`, `form_type`, `user_input`, `action` | `status`, `user_id`, `message` |
