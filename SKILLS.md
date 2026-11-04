# OASIS Loyalty Agent Skills & Operating Rules (`SKILLS.md`)

This guide specifies how autonomous AI agents, n8n workflows, and chat assistants should coordinate with the **8 Enterprise MCP Tools**.

---

## 1. Domain Map & Tool Routing

| Domain | Tool Name | Primary Responsibilities |
| :--- | :--- | :--- |
| **Identity & Pass** | `get_member_profile` | Unified identity, points balance, cash rebate equivalent (MYR), QR scanner token, physical card check, expiring points warning. |
| **Audit & Ledgers** | `get_member_history` | Transaction receipts, invoice history, and points credit/debit audit logs. |
| **Voucher Wallet** | `list_available_vouchers` | Active, used, or expired vouchers with claim terms and expiry warnings. |
| **Redemptions & POS** | `manage_voucher_redemption` | Two-phase redemption: (1) `quote` to check point shortfall, (2) `barcode` to produce 15-minute optical cashier scanner tokens. |
| **Marketing & FAQs** | `explore_offers_and_faq` | Active dining promotions, 14 live marketing hero banners, and support FAQs. |
| **Program & VIP Tiers**| `get_program_rules_and_tiers`| VIP upgrade criteria (Basic, Duke, Super Duke), earn rate (1 pt/RM 1), and chop-chop stamp cards. |
| **Store Directory** | `lookup_outlets` | Outlets, opening hours, contact numbers, and Google Maps navigation links. |
| **Lifecycle & Forms**| `manage_member_account` | Dynamic CRM form inspection (`get_form`), member registration (`register`), profile updates, and digital wallet top-ups. |

---

## 2. Agent Behavioral Playbooks

### A. Pre-Check Quote Before PIN (Voucher Redemption)
- **Never trigger a 2FA PIN request blindly.**
- Always run `manage_voucher_redemption(action='quote', voucher_or_campaign_id=...)` first.
- If member balance is insufficient (`can_claim == false`), inform the member of their exact shortfall (`shortfall`) and suggest ways to earn points.
- If eligible (`can_claim == true`), ask the member for confirmation before prompting for the 4-digit security PIN.

### B. Dynamic Form Schema Inspection
- When onboarding a new customer or registering a member:
  1. Call `manage_member_account(action='get_form', form_id=1)`.
  2. The tool returns the live CRM schema (e.g. `Full Name`, `Phone Number`, `Gender`, `Birthday`, `State`, `Password`).
  3. Prompt the user only for the required fields defined in `fields` where `is_required == true`.
  4. Submit the registration with `manage_member_account(action='register', data={...})`.
- This ensures zero-code breakage when CRM administrators change form fields.

### C. Digital Accounts vs. Physical Cards
- Check `has_physical_card`. If `false`:
  - Output **Card Number:** `None (Digital Membership)`.
  - Display the member's **Referral Code** separately (e.g. `0A2BSK`). Never confuse the referral code with a physical card number.
- Account validity is **Lifetime (No Expiry)** unless explicitly revoked.
