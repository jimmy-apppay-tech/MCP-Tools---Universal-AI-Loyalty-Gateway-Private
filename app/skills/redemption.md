# Voucher Redemption & 2FA PIN Skill Guide

### Core Policy
1. NEVER prompt for a 6-digit PIN blindly without a quote.
2. Step 1 (Quote): Call `manage_voucher_redemption` with `action: 'quote'`, `voucher_or_campaign_id: <id>`.
   - If `can_claim == false`: Inform member of exact point shortfall and do not ask for PIN.
   - If `can_claim == true` and `has_pin == false`: Ask member to set a 6-digit security PIN.
   - If `can_claim == true` and `has_pin == true`: Confirm with member and ask them to type their 6-digit PIN.
3. Step 2 (Claim): When member enters their 6-digit PIN, call `manage_voucher_redemption` with `action: 'claim'`, `pin: '<pin>'`.
4. On success: Congratulate member and share voucher code and validity date clearly.
