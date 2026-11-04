# scripts/plan_data.py
import json

USED_20 = [
    # --- PHASE 1: SAFE READS & DISCOVERY (GUEST & MEMBER) ---
    {
        "id": 1,
        "endpoint": "/campaign/search",
        "method": "GET",
        "tool": "browse_campaigns",
        "category": "Campaigns & Contests",
        "badge": "Public Safe Read",
        "badge_color": "emerald",
        "why": "Discovers active brand promotions, seasonal contests, and lucky draws that guests and members can participate in without login.",
        "query": "Are there any contests or lucky draws running this month?",
        "reply": "Yes! 2 active campaigns:\n1. Spend & Win Gold Bar: Spend RM50 in a single receipt to enter weekly draw.\n2. Double Stamp Weekend: 2x stamps every Sat & Sun at all outlets!"
    },
    {
        "id": 2,
        "endpoint": "/post/promo (Combined with /post/details/{id} & /post/category/promo)",
        "method": "GET",
        "tool": "view_promotions",
        "category": "Content & Marketing",
        "badge": "Public Safe Read",
        "badge_color": "emerald",
        "why": "Consolidated marketing engine: Fetches active promotion lists (/post/promo), filters deals by category (/post/category/promo like Monthly, Student, Seasonal), and retrieves fine-print T&Cs (/post/details/{id}) on demand.",
        "query": "What student or monthly promos do you have, and what are the terms?",
        "reply": "We have 2 active deals in Monthly Promotions:\n1. Coffee & Pastry Combo: RM14.90 (Valid daily 2PM-6PM)\n2. Student Exclusive: 15% off total bill with valid student ID.\nAsk me about any promo for full terms & conditions!"
    },
    {
        "id": 3,
        "endpoint": "/post/banner",
        "method": "GET",
        "tool": "get_promo_banners",
        "category": "Content & Marketing",
        "badge": "Public Visual Assets",
        "badge_color": "emerald",
        "why": "Delivers high-resolution graphical promotional banner URLs (image src) for the WebApp hero carousel and rich media cards.",
        "query": "Show me the visual promo banners for the current campaign.",
        "reply": "Here are our latest visual highlights:\n• Year-End Carnival 2026: [Banner Image]\n• Festive Coffee Pass: [Banner Image]\nTap any banner to view participating branches!"
    },
    {
        "id": 4,
        "endpoint": "/outlet",
        "method": "GET",
        "tool": "lookup_outlets",
        "category": "Store Locator",
        "badge": "Public Safe Read",
        "badge_color": "emerald",
        "why": "Searches physical branch locations, operating hours, outlet phone numbers, and addresses so customers can easily find nearby stores.",
        "query": "Where is your store in Puchong and what time does it close?",
        "reply": "Our Puchong outlet is at IOI Mall Puchong (Lot G-22, Ground Floor). Open daily 10:00 AM – 10:00 PM. Phone: 03-80701122."
    },
    {
        "id": 5,
        "endpoint": "/member/types",
        "method": "GET",
        "tool": "get_tier_rules",
        "category": "Loyalty Program Rules",
        "badge": "Public Safe Read",
        "badge_color": "emerald",
        "why": "Retrieves official membership classification rules, qualification spend thresholds, and VIP tier benefits (Bronze, Silver, Gold, Platinum).",
        "query": "What are the VIP tiers and how do I become a Gold member?",
        "reply": "Here are our membership tiers:\n• Bronze (Entry): 1 pt per RM1 spent\n• Silver (RM500 spend): 1.25x pts + Free birthday drink\n• Gold (RM1,500 spend): 1.5x pts + 10% dining discount + VIP parking"
    },
    {
        "id": 6,
        "endpoint": "/search/user",
        "method": "GET",
        "tool": "lookup_by_phone",
        "category": "Identity Resolution & Tenant Isolation",
        "badge": "Strict Phone Binder",
        "badge_color": "blue",
        "why": "Strict identity binder. Automatically binds the authenticated caller's phone number to their specific Member ID, blocking cross-user leaks.",
        "query": "Hi! Can you check my membership status?",
        "reply": "Hi Jimmy! We verified your bound phone number (+601130516004) to your account (#11406 - VIP Gold Tier). Your account is active and in good standing!"
    },
    {
        "id": 7,
        "endpoint": "/user/point/{id}",
        "method": "GET",
        "tool": "get_my_points",
        "category": "Balance & Wallet",
        "badge": "Member Safe Read",
        "badge_color": "emerald",
        "why": "Retrieves real-time loyalty point balances, stored wallet cash credits, and upcoming point expiration dates for the authenticated user.",
        "query": "How many points do I have right now, and when do they expire?",
        "reply": "You currently have 1,250 loyalty points (equivalent to RM12.50 instant cashback). 150 points will expire on 31 Dec 2026."
    },
    {
        "id": 8,
        "endpoint": "/user/card/{id}",
        "method": "GET",
        "tool": "get_my_card",
        "category": "Digital Card",
        "badge": "Barcode Generator",
        "badge_color": "blue",
        "why": "Fetches the customer's digital membership card number, QR/barcode payload, tier status, and expiration date to present at cashier checkout.",
        "query": "Show me my membership barcode so the cashier can scan it.",
        "reply": "Here is your VIP Gold digital card!\n• Card No: 8840-1928-4410\n• Tier: VIP Gold (1.5x points)\n[Digital Barcode: 8840-1928-4410 ready for optical scanning]"
    },
    {
        "id": 9,
        "endpoint": "/details/user/{id}",
        "method": "GET",
        "tool": "get_my_profile",
        "category": "Profile & Status",
        "badge": "User-Scoped",
        "badge_color": "emerald",
        "why": "Queries personal membership profile details including registered name, birthday month, join date, and VIP tier status.",
        "query": "Can you check what birthday month you have registered for me?",
        "reply": "Your profile is registered as Jimmy Tan, birthday on 14 August. Your special Birthday Free Drink voucher unlocks on 1st August!"
    },
    {
        "id": 10,
        "endpoint": "/user/reward/{id}",
        "method": "GET",
        "tool": "get_my_vouchers",
        "category": "Rewards & Vouchers",
        "badge": "Active vs Upcoming",
        "badge_color": "emerald",
        "why": "Fetches the customer's full voucher wallet (all 9 vouchers) and clearly segments them into Active (ready to use) vs. Upcoming/Locked.",
        "query": "Show all my vouchers. I think I have 9 vouchers in total.",
        "reply": "You have 9 total vouchers in your wallet:\n\n🟢 Ready to Use Now (3 Active):\n1. RM10 Cash Voucher (Exp: 31 Oct) [Tap to Show Cashier QR]\n2. Free Americano Coffee (Exp: 15 Nov) [Tap to Show Cashier QR]\n3. 15% Weekend Dining (Exp: 28 Oct) [Tap to Show Cashier QR]\n\n⏳ Unlocks in Future (6 Upcoming):\n4. Birthday Free Meal (Unlocks 1 Aug)\n5. Year-End Holiday RM20 (Unlocks 1 Dec)\n6-9. 4x Monthly Free Drink Perks (Unlocks 1st of Nov, Dec, Jan, Feb)"
    },
    {
        "id": 11,
        "endpoint": "/member/rewards/stamp",
        "method": "GET",
        "tool": "view_stamp_progress",
        "category": "Stamps & Gamification",
        "badge": "Member Safe Read",
        "badge_color": "emerald",
        "why": "Inspects the customer's digital chop card progress, showing completed stamps versus required threshold for rewards (e.g. 7/10 stamps).",
        "query": "How many coffee stamps do I have on my chop card?",
        "reply": "You currently have 7 out of 10 stamps collected on your Coffee Club Card! ☕ Collect 3 more stamps to unlock your Free Ceramic Mug."
    },
    {
        "id": 12,
        "endpoint": "/user/transaction/{id}",
        "method": "GET",
        "tool": "get_my_receipts",
        "category": "Transaction & Spend Ledger",
        "badge": "Spend Audit",
        "badge_color": "emerald",
        "why": "Allows customers to audit past spend transactions, payment methods (credit card, cash, e-wallet), store branch, tax invoice, and points earned.",
        "query": "Find my spend transaction and payment history.",
        "reply": "Here are your recent spend transactions:\n• 25 Oct, 3:42 PM @ Mid Valley: Spent RM 84.50 | Paid: Credit Card | Earned: +84 pts (Inv #INV-9921)\n• 18 Oct, 1:15 PM @ 1 Utama: Spent RM 32.00 | Paid: E-Wallet | Earned: +32 pts (Inv #INV-8810)\nTotal Lifetime Spend: RM 1,420.00"
    },

    # --- PHASE 2: ONBOARDING, PROFILE & MUTATIONS ---
    {
        "id": 13,
        "endpoint": "/register",
        "method": "POST",
        "tool": "register_customer",
        "category": "Onboarding & WebApp Login",
        "badge": "Zero-App Signup",
        "badge_color": "blue",
        "why": "Provisions a new member account instantly, capturing contact and name with auto-fill and setting a 4-digit PIN for secure access.",
        "query": "Hi, I want to sign up as a member! My name is Sarah.",
        "reply": "Welcome Sarah! 🎉 You are officially registered with +60123456789. We've credited 100 Welcome Points to your new account. Tap your member card to explore!"
    },
    {
        "id": 14,
        "endpoint": "/profile/update",
        "method": "POST",
        "tool": "update_my_profile",
        "category": "Profile & Status",
        "badge": "Self-Service",
        "badge_color": "blue",
        "why": "Enables members to update their profile details (name, email, birthday, gender, delivery address). Sensitive phone changes require 2FA SMS TAC.",
        "query": "Update my email to alex.tan@gmail.com and set my birthday to 1995-08-14.",
        "reply": "Your profile has been updated successfully!\n• Email: alex.tan@gmail.com\n• Birthday: 14 August 1995\nYour birthday surprise voucher will arrive on the 1st of August!"
    },
    {
        "id": 15,
        "endpoint": "/topup",
        "method": "POST",
        "tool": "request_wallet_topup",
        "category": "Balance & Wallet",
        "badge": "Payment Link Gate",
        "badge_color": "amber",
        "why": "Initiates an online wallet reload. Generates a secure FPX/Stripe payment link; upon bank payment confirmation, credits stored value to the user wallet.",
        "query": "I want to top up RM50 into my wallet.",
        "reply": "Here is your secure topup payment link for RM 50.00:\n👉 https://pay.app360.my/topup/tx_998124\n\nPay via FPX Online Banking, GrabPay, or Credit Card. Your wallet balance will be credited instantly upon payment confirmation!"
    },
    {
        "id": 16,
        "endpoint": "/send/tac",
        "method": "POST",
        "tool": "auth_send_tac",
        "category": "Authentication & 2FA",
        "badge": "2FA Security Gate",
        "badge_color": "amber",
        "why": "Sends a one-time 6-digit SMS OTP to the customer's physical SIM card before sensitive profile changes or high-stakes balance transactions.",
        "query": "I need to verify my phone number to update my account.",
        "reply": "Sure thing! To keep your account secure, I've just sent a 6-digit verification code via SMS to your mobile (*6004). Please reply with the 6 digits!"
    },
    {
        "id": 17,
        "endpoint": "/verify/tac",
        "method": "POST",
        "tool": "auth_verify_tac",
        "category": "Authentication & 2FA",
        "badge": "180s OTP Timeout",
        "badge_color": "amber",
        "why": "Validates the user's 6-digit OTP code against the CRM within 180 seconds to grant temporary elevation for high-stakes actions.",
        "query": "My code is 482910.",
        "reply": "Verified successfully! Your account credentials have been confirmed."
    },
    {
        "id": 18,
        "endpoint": "/member/voucher/redeem",
        "method": "POST",
        "tool": "show_voucher_qr",
        "category": "Rewards & Vouchers",
        "badge": "Cashier Scan QR",
        "badge_color": "amber",
        "why": "Renders a high-contrast optical QR code & barcode on customer's phone screen with a 15-minute timer for store cashier to scan with their POS barcode gun.",
        "query": "Show QR for my Free Americano voucher so cashier can scan it.",
        "reply": "Voucher Activated for Checkout!\n\n[ 📷 Optical Cashier QR: APP10-8842-COF ]\n[ |||| || ||||| Barcode: 88429901 ]\n• Item: 1x Regular Americano Coffee (Free)\n• Timer: Valid for next 15 minutes\n\nPlease show this QR code to the cashier scanner now!"
    },
    {
        "id": 19,
        "endpoint": "/stamp/redeem",
        "method": "GET",
        "tool": "redeem_stamp",
        "category": "Stamps & Gamification",
        "badge": "Reward Conversion",
        "badge_color": "amber",
        "why": "Enables digital chop card holders to convert a completed punch card (10 coffee stamps) into a tangible reward claim code.",
        "query": "I've collected 10 stamps on my coffee card! Can I redeem the reward?",
        "reply": "Awesome! 10 stamps deducted. Your reward code is STAMP-MUG-882. Show this to the counter to collect your Limited Edition Ceramic Mug!"
    },
    {
        "id": 20,
        "endpoint": "/campaign/claim",
        "method": "POST",
        "tool": "claim_campaign",
        "category": "Campaigns & Contests",
        "badge": "1-Tap Wallet Claim",
        "badge_color": "blue",
        "why": "Allows members to claim or enroll into an open public promotion or limited-quantity seasonal flash voucher directly into their wallet.",
        "query": "Claim the Weekend RM5 Flash Voucher for me!",
        "reply": "Claimed! The RM5 Flash Voucher has been added to your wallet (Code: FLASH-5050). Valid until this Sunday midnight!"
    }
]

EXCLUDED_28 = [
    {
        "endpoint": "/spend",
        "method": "POST",
        "group": "POS Hardware & Financial Ledger",
        "risk": "Critical Risk",
        "why": "POS cashier terminal endpoint to deduct stored value or record in-store cash sales. Giving conversational AI access would allow malicious prompt injection to fake spending or drain customer balances."
    },
    {
        "endpoint": "/void",
        "method": "POST",
        "group": "POS Hardware & Financial Ledger",
        "risk": "Critical Risk",
        "why": "POS cashier endpoint to reverse or cancel completed sales transactions. Strictly reserved for verified store managers on physical cash register hardware."
    },
    {
        "endpoint": "/staff/login",
        "method": "POST",
        "group": "Staff & Admin Authentication",
        "risk": "High Security",
        "why": "Internal employee and cashier portal login. The customer-facing conversational gateway must never handle or expose staff credentials or manager accounts."
    },
    {
        "endpoint": "/details/staff/{id}",
        "method": "GET",
        "group": "Staff & Admin Authentication",
        "risk": "High Privacy",
        "why": "Exposes employee internal IDs, cashier PINs, and staff phone numbers. Direct violation of internal privacy and staff safety if queried by external users."
    },
    {
        "endpoint": "/delete/user/{id}",
        "method": "DELETE",
        "group": "Data Destruction & Governance",
        "risk": "Catastrophic Risk",
        "why": "Permanently deletes member records, loyalty points, and purchase history. Handled exclusively by certified DPO compliance teams via formal back-office channels."
    },
    {
        "endpoint": "/user/adjust/tier/{id}",
        "method": "POST",
        "group": "Merchant Parameter Mutation",
        "risk": "High Abuse Risk",
        "why": "Internal management override to manually promote or demote VIP membership levels. AI must never possess the capability to upgrade tiers outside verified spending rules."
    },
    {
        "endpoint": "/campaign/gift",
        "method": "POST",
        "group": "Admin & Merchant Management Override",
        "risk": "High Abuse & Secondary Resale Risk",
        "why": "Per business rules, ONLY Admins can gift vouchers to users (e.g. CSR goodwill, apology rewards, VIP bonuses). End-users/customers cannot transfer or gift vouchers to other users, preventing secondary voucher trading, account draining, and fraud."
    },
    {
        "endpoint": "/member/voucher/create",
        "method": "POST",
        "group": "Merchant Campaign Creation",
        "risk": "Financial Risk",
        "why": "Marketing CMS endpoint to generate new voucher batches, set discount values, and allocate marketing budgets. Reserved exclusively for merchant brand executives."
    },
    {
        "endpoint": "/user/add/card/{id}",
        "method": "POST",
        "group": "Cashier Card Binding",
        "risk": "POS Hardware",
        "why": "Cashier terminal endpoint to link physical plastic RFID cards to digital member accounts at customer service counters. Not applicable in headless phone-first chat."
    },
    {
        "endpoint": "/member",
        "method": "GET",
        "group": "Bulk Data Leakage Risk",
        "risk": "PDPA / GDPR Violation",
        "why": "Dumps every single customer account across the merchant's entire database. Exposing this to external AI or callers would create a catastrophic privacy breach."
    },
    {
        "endpoint": "/transaction/view",
        "method": "GET",
        "group": "Bulk Financial Ledger",
        "risk": "Commercial Confidentiality",
        "why": "Global merchant sales and revenue feed across all store branches. Customers only have permission to view their personal transactions via /user/transaction/{id}."
    },
    {
        "endpoint": "/member/rewards/voucher",
        "method": "GET",
        "group": "Merchant System Catalog",
        "risk": "Architecture Cleanliness",
        "why": "Raw global voucher template catalog across all campaigns. Customers query their personal wallet rewards via /user/reward/{id} rather than the entire merchant system inventory."
    },
    {
        "endpoint": "/user/info/{id}",
        "method": "GET",
        "group": "Redundant Endpoint",
        "risk": "Architecture Cleanliness",
        "why": "Redundant internal member lookup endpoint. Completely superseded by /details/user/{id} and /search/user which are phone-anchored."
    },
    {
        "endpoint": "/user/login",
        "method": "POST",
        "group": "Legacy Password Auth",
        "risk": "Friction & Insecurity",
        "why": "Requires email and password input. Fully eliminated in favor of seamless phone-first SIM verification (/send/tac and WebApp PIN)."
    },
    {
        "endpoint": "/voucher/redeem",
        "method": "POST",
        "group": "Redundant Legacy Endpoint",
        "risk": "Deprecated API",
        "why": "Legacy duplicate redemption endpoint without modern voucher tracking metadata. Replaced by /member/voucher/redeem."
    },
    {
        "endpoint": "/member/voucher/view",
        "method": "GET",
        "group": "Redundant Endpoint",
        "risk": "Internal Only",
        "why": "Internal cashier voucher inspection view. Customer reward listings are cleanly surfaced via /user/reward/{id}."
    },
    {
        "endpoint": "/campaign/details/{id}",
        "method": "GET",
        "group": "Redundant Endpoint",
        "risk": "Architecture Cleanliness",
        "why": "Duplicate single campaign lookup. Replaced by /campaign/search and /campaign/claim which already deliver complete campaign metadata in unified payloads."
    },
    {
        "endpoint": "/post/info",
        "method": "GET",
        "group": "Informational News Feed",
        "risk": "Redundant Endpoint",
        "why": "General brand informational articles (e.g. corporate announcements). Replaced by conversational FAQ and real-time branch queries via /outlet."
    },
    {
        "endpoint": "/post/category/info",
        "method": "GET",
        "group": "CMS Hierarchy",
        "risk": "Architecture Cleanliness",
        "why": "Internal CMS tree hierarchy for informational blog categories. Completely irrelevant for conversational WhatsApp interactions."
    },
    {
        "endpoint": "/post/category/promo",
        "method": "GET",
        "group": "CMS Hierarchy",
        "risk": "Architecture Cleanliness",
        "why": "Internal CMS category list for promotional articles. Direct promotional items are queried directly through /post/promo."
    },
    {
        "endpoint": "/post/details/{id}",
        "method": "GET",
        "group": "Deep CMS Article Lookup",
        "risk": "Heavy GUI Payload",
        "why": "Full HTML blog post markup for mobile webviews. Conversational AI extracts concise, readable highlights directly from /post/promo instead."
    },
    {
        "endpoint": "/form/details/{id}",
        "method": "GET",
        "group": "App GUI Form Builder",
        "risk": "App Specific",
        "why": "Dynamic JSON schema builder used to render custom survey forms inside mobile app screens. Irrelevant for conversational text dialogues."
    },
    {
        "endpoint": "/message/email",
        "method": "POST",
        "group": "Marketing Broadcast Tool",
        "risk": "Spam & Cost Runaway",
        "why": "Merchant mass email campaign blast tool. Conversational AI communicates with the customer directly in the active WhatsApp/SMS chat thread."
    },
    {
        "endpoint": "/message/notification",
        "method": "POST",
        "group": "Mobile App Push Notification",
        "risk": "App Specific",
        "why": "APNS/FCM mobile app push notification dispatcher. Not applicable in a zero-app, phone-first conversational gateway."
    },
    {
        "endpoint": "/message/sms",
        "method": "POST",
        "group": "Bulk SMS Broadcast",
        "risk": "Spam & Cost Runaway",
        "why": "Unrestricted bulk marketing SMS blast tool. Excluded to protect merchant SMS credits; SMS is strictly reserved for security 2FA OTPs (/send/tac)."
    },
    {
        "endpoint": "/country",
        "method": "GET",
        "group": "Static Dropdown Table",
        "risk": "Web Form Legacy",
        "why": "Static ISO country dropdown list for old HTML select inputs. Phone-first gateway automatically parses international dialing codes (+60, +65) from the phone number."
    },
    {
        "endpoint": "/state",
        "method": "GET",
        "group": "Static Dropdown Table",
        "risk": "Web Form Legacy",
        "why": "Static administrative state dropdown list. Replaced by natural language branch search queries via /outlet."
    },
    {
        "endpoint": "/location",
        "method": "GET",
        "group": "Static Dropdown Table",
        "risk": "Web Form Legacy",
        "why": "Static district and city lookup table. Irrelevant for conversational AI; users simply ask 'nearest outlet in Puchong' which /outlet handles natively."
    }
]

# Aliases for backwards compatibility
USED_15 = USED_20
USED_16 = USED_20
EXCLUDED_32 = EXCLUDED_28
EXCLUDED_33 = EXCLUDED_28

if __name__ == '__main__':
    print(f"Loaded: {len(USED_20)} used customer tools, {len(EXCLUDED_28)} excluded endpoints. Total = {len(USED_20) + len(EXCLUDED_28)}")
