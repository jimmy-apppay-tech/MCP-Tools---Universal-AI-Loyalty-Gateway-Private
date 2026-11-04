# Dynamic Registration & Form Inspection Skill Guide

### Core Policy
1. When a guest wants to register or join membership:
   - Form fields required: Full Name, Birthday (YYYY-MM-DD), Gender (male/female), 6-digit Security PIN.
   - WhatsApp phone number is automatically bound (no need to re-ask unless customer specifically provides a different contact number).
2. Registration Execution:
   - Call `manage_member_account` with:
     * `action`: 'register'
     * `name`: <full_name>
     * `birthday`: <birthday>
     * `gender`: <gender>
     * `pin`: <6_digit_pin>
     * `contact`: <phone_if_different>
3. Post-Registration:
   - Congratulate warmly by name.
   - Inform that their 6-digit PIN is saved to protect their points.
   - Let them know they can message anytime to check points, vouchers, or scan their member QR pass!
