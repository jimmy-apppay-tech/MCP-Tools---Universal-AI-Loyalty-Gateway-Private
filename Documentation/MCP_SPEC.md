# Loyalty Gateway MCP Spec

## Endpoints

| Purpose | Method | Endpoint |
| :--- | :--- | :--- |
| MCP Read (Streamable HTTP) | `POST` | `http://app360-mcp:8000/mcp/read` |
| MCP Write (Streamable HTTP) | `POST` | `http://app360-mcp:8000/mcp/write` |
| MCP Meta Flow (Admin Key) | `POST` | `http://app360-mcp:8000/mcp/meta-flow` |
| Verify Password (Starts Verified Session) | `POST` | `http://app360-mcp:8000/api/v2/security/verify_password` |
| Health Check | `GET` | `http://app360-mcp:8000/health` |

## Headers

All tools use the same headers:

- `Content-Type: application/json`
- `x-tenant-id: <tenant_id>` (or `?tenant_id=<tenant_id>`)
- `Authorization: Bearer <api_key>` or `x-api-key: <api_key>` *(use your CRM API key)*
- `/mcp/meta-flow` requires a separate `<admin_api_key>`.

### Example Request

```bash
curl -X POST http://app360-mcp:8000/mcp/read \
  -H "Content-Type: application/json" \
  -H "x-tenant-id: <tenant_id>" \
  -H "Authorization: Bearer <api_key>" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"member_profile","arguments":{"user_id":"601130516004","fields":["points"]}}}'
```

## Tools

`*` = required · `user_id` accepts a **CRM user ID or phone number**.  
*(Note: For a single-call member snapshot, use `member_profile` with `fields: ["basic", "tier", "wallet", "points", "vouchers"]`. Only expose the tools your agent needs.)*

| Tool Name | Access | What It Does | CRM API | Parameters | Output |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `member_profile` | Read | Get member profile, tier, points, wallet, vouchers, stamps, or QR (fetch only required info via `fields`). | `GET /details/user/{id}`, `/user/point/{id}`, `/user/reward/{id}`, `/user/card/{id}`, `/member/rewards/stamp` | `user_id / phone*`, `fields[]` (`basic`, `tier`, `wallet`, `points`, `vouchers`, `stamps`, `card`, `qr`, `referral`) | Returns only requested `fields` (e.g. `fields=["points"]` → `user_id`, `point_balance`) |
| `member_points_transaction` | Read | Get member points history. | `GET /user/point/{id}` | `user_id / phone*`, `limit`, `offset` | `user_id`, `point_balance`, `point_history[]` |
| `member_transaction` | Read | Get member purchase receipts & spend history. | `GET /user/transaction/{id}` | `user_id / phone*`, `limit`, `offset` | `user_id`, `transactions[]` |
| `member_status` | Read | Check if a phone number is already registered or available. | `GET /search/user` | `user_id / phone*` | `status` (`already_registered`, `available`), `user_id` |
| `form_schema` | Read | Get dynamic registration or profile form fields. | `GET /form/details/{id}` | `form_id` | `form_schema`, `required_fields[]` |
| `member_register` | Write | Register a new member. | `POST /register` | `data{}*`, `idempotency_key` | `status`, `user_id`, `message` |
| `member_update_profile` | Write (Verified Session) | Update an existing member's profile. | `POST /profile/update` | `user_id / phone*`, `data{}*` | `status`, `user_id`, `message` |
| `voucher_owned_list` | Read | List vouchers the member already owns in their wallet. | `GET /user/reward/{id}` | `user_id / phone*`, `status` (`active`, `used`, `all`) | `user_id`, `count`, `vouchers[]` (`id`, `title`, `code`, `expires_at`) |
| `voucher_list` | Read | List rewards available to claim with points, or check point cost. | `GET /campaign/search`, `/campaign/details/{id}` | `user_id / phone*`, `action*` (`list_redeemable`, `quote`), `voucher_or_campaign_id` | `status`, `point_balance`, `rewards[]` |
| `voucher_pass` | Read (Verified Session) | Generate a cashier QR or 15-minute barcode to use an owned voucher. | `GET /user/reward/{id}` | `user_id / phone*`, `action*` (`show_pass`, `barcode`), `voucher_or_campaign_id*`, `password` (deprecated) | `status`, `barcode`, `cashier_redemption_code` |
| `reward_claim` | Write (Verified Session) | Spend points or stamps to claim a reward into the member's wallet. | `POST /reward/claim`, `POST /user/reward/stamp/claim` | `user_id / phone*`, `action*` (`claim`, `claim_stamp`), `voucher_or_campaign_id*`, `reward_amount`, `idempotency_key`, `password` (deprecated) | `status`, `rewards[]`, `message` |
| `member_tier_list` | Read | Get membership tier rules and earn/rebate rates. | `GET /tiers` | *(None)* | `tiers[]`, `earn_rate` |
| `outlet_list` | Read | Search store locations, hours, phone numbers, and map links. | `GET /outlet` | `state_or_city`, `keyword` | `total_outlets_found`, `outlets[]` (`outlet_name`, `address`, `operating_hours`, `google_maps_url`) |
| `marketing_info` | Read | Get active promotions, campaigns, banners, and info pages. | `GET /post/promo`, `/post/banner`, `/post/info`, `/campaign/search` | `category` (`all`, `campaigns`, `promotions`, `banners`, `deals`, `info`), `campaign_id`, `limit` | `promotions[]`, `campaigns[]`, `banners[]`, `info_pages[]` |
| `admin_meta_flow` | Admin Only | Compile or sync WhatsApp Meta Flows (hidden from chatbot). | `GET /form/details/{id}` + Meta Graph API | `action*` (`compile_meta_flow`, `sync_meta_flow`), `form_id` | `status`, `flow_id`, `message` |
