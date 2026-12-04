# Session Handover — Universal AI Loyalty Gateway & WhatsApp Bot

## 1. Current Infrastructure & Git State
- **Server:** Migrated off Render to DigitalOcean (`http://app360-mcp:8000` internal / `https://n8n.app360.my` for n8n).
- **Repositories:** Both `origin/main` and `company/main` (`https://github.com/apppay-dev/app360-mcp.git`) are synced at commit `1d1cf33`.
- **n8n Workflow:** `qbs6EG2nSNfcB4w2` on `https://n8n.app360.my`.

---

## 2. Recent Changes Completed
1. **Single-Device Token / Session Invalidation (`1d1cf33`):**
   - Updated `check_session` in `app/mcp/domains/account_lifecycle.py` (lines 1662–1669) so that any non-`000` CRM response `code` or HTTP `401`/`403` from `https://oasis.crm.app360.my/user/profile` returns `{"status": "invalid_token", "valid": False}`.
   - n8n's `Unified Intent & Registration Classifier` calls `manage_member_account` (`action: "check_session"`) for protected member actions and clears `sd.authSessions[phone]` + prompts **"Invalid Token — A new device is detected, please log in again to continue."** when `invalid_token` is returned.
   - *Pending verification:* Needs DigitalOcean redeploy of `1d1cf33` and live WhatsApp test after logging into the mobile app on another device.

2. **Outlets Menu Restored (`qbs6EG2nSNfcB4w2`):**
   - Removed the `View Outlets` `cta_url` link-button fast-path from `Unified Intent & Registration Classifier` (`PUT status: 200`).
   - Tapping **Outlets** now uses the previous state-selector list (`Please select your state to view our store branches`).

3. **Earlier Migration & Bot Fixes (already deployed/synced):**
   - `app/core/config.py`: `get_allowed_keys_list()` includes `CRM_API_KEY`; `IMAGE_BASE_URL` defaults to `http://app360-mcp:8000`.
   - `app/mcp/domains/outlets.py` & `app/mcp/domains/vouchers.py`: Replaced hardcoded Render URLs with `IMAGE_BASE_URL`.
   - `app/services/card_renderer.py` & `app/assets/fonts/`: Switched QR/member pass fonts to Montserrat (`Regular`, `SemiBold`, `Bold`).
   - n8n `qbs6EG2nSNfcB4w2`: Switched all gateway nodes to `http://app360-mcp:8000`, removed Render keep-alive nodes, added daily ad banner (`https://oasis.crm.app360.my/post/banner`), internal media upload to Meta, and separated Points (`Loyalty Agent`) vs. Credit/Wallet Balance (`walletBalance`).

---

## 3. Open / Next Items to Test
1. **Redeploy `1d1cf33` on DigitalOcean** and test:
   - Log into the mobile app on another device -> query member info on WhatsApp -> confirm WhatsApp shows **Invalid Token** and asks to log in again.
2. **Verify Outlets** in WhatsApp -> confirm tapping **Outlets** shows the state-selector list (and check any location queries like `"any outlet in puchong?"`).
