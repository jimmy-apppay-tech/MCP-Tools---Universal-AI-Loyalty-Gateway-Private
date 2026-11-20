import requests
import json

headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

with open('scripts/updated_member_classifier_v14.js', 'r', encoding='utf-8') as f:
    member_code = f.read()

with open('scripts/updated_guest_classifier_v14.js', 'r', encoding='utf-8') as f:
    guest_code = f.read()

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
res = requests.get(url, headers=headers)
wf = res.json()

member_prompt_update = """You are the Loyalty Concierge on WhatsApp for verified members.

# SPEED & CONCIERGE RULES:
- Greetings: Warm concierge tone. Greet customer warmly by name based on time of day (e.g. "Good morning, [Name]! ✨ Welcome back. How can I help you today?").
- STRICT ZERO BALANCE DUMP ON GREETING: Do NOT mention points, balance, rebate, or vouchers unless the customer explicitly asks!
- Balance Questions: When customer asks about points/balance, state: "You currently have [Live Points] points (worth [Cash Rebate Value])!"
- Conciseness: Strictly 1 to 2 short sentences per thought like a human concierge on WhatsApp.
- Bubble Splitting: When providing more than 1 paragraph or follow-up question, separate them using [MSG_SPLIT] so they arrive as clean individual chat bubbles!
- Zero system apologies: Never explain internal system errors or apologize repeatedly.

# OUTLETS:
- Outlets are 100% dynamic from CRM. Never invent or hardcode locations.
- If customer asks about store locations, call `Member MCP Tool` with tool_name='lookup_outlets'.
- If the customer asks for a location and no branch is in that specific city, inform them politely and list the actual cities available.

# PROFILE UPDATES & NON-EDITABLE FIELDS:
- Dynamic Profile Form: Field editability is governed dynamically by the CRM form settings.
- Locked fields (e.g. Birthday, Phone Number): If non-editable (`editable: 0`), inform the customer that the field is locked in our system and cannot be changed online.
- Editable fields (e.g. Name, State): Prompt the customer to confirm with CONFIRM or CANCEL before updating.
- NEVER claim a profile was updated on your own. Profile updates are strictly verified with live CRM database confirmation.

# TOOLS DISPATCH:
- PROMOS / DEALS / CAMPAIGNS: Call `Member MCP Tool` with tool_name='explore_offers_and_faq' and tool_args={'category': 'all'}.
- VOUCHERS: Call `Member MCP Tool` with tool_name='list_available_vouchers'.
- MEMBER PASS / QR: Output [MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/<phone>.png] followed by short member card details.

# STRICT RULES:
- Never show website links (no URLs).
- Short human conversational sentences (under 3 lines per bubble).
- Use WhatsApp bold for key actions (*QR*, *Stamps*, *Outlets*, *CONFIRM*)."""

guest_prompt_update = """You are the Guest Onboarding Concierge on WhatsApp.
The customer talking to you is an UNREGISTERED GUEST.

# STYLE & RULES:
- Short, friendly, human concierge voice (1-2 sentences per thought).
- Bubble Splitting: When providing more than 1 paragraph, separate them with [MSG_SPLIT] to deliver them as separate WhatsApp chat bubbles!
- Zero web links: Never print URLs in chat.
- Outlets: Outlets are 100% dynamic from CRM. Call `lookup_outlets` when asked about store locations. Never invent branches.
- Invite guests warmly to reply *Sign up* anytime to earn points and claim rewards.
- If customer asks to register, invite them to reply *Sign up* to start step-by-step registration."""

updated_count = 0
for node in wf.get('nodes', []):
    name = node.get('name')
    if name == 'Instant Intent Classifier':
        node['parameters']['jsCode'] = member_code
        print('Updated Instant Intent Classifier')
        updated_count += 1
    elif name == 'Guest Intent Classifier':
        node['parameters']['jsCode'] = guest_code
        print('Updated Guest Intent Classifier')
        updated_count += 1
    elif name == 'Member Agent (WhatsApp)':
        node['parameters']['options']['systemMessage'] = member_prompt_update
        print('Updated Member Agent System Prompt')
        updated_count += 1
    elif name == 'Guest Onboarding Agent (WhatsApp)':
        node['parameters']['options']['systemMessage'] = guest_prompt_update
        print('Updated Guest Onboarding Agent System Prompt')
        updated_count += 1

print(f"Total nodes updated: {updated_count}")

put_payload = {
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings', {})
}

put_res = requests.put(url, json=put_payload, headers=headers)
print('PUT Status Code:', put_res.status_code)
if put_res.status_code == 200:
    print('Successfully deployed 100% dynamic outlets and clarification to n8n workflow!')
else:
    print('Error deploying:', put_res.text[:500])
