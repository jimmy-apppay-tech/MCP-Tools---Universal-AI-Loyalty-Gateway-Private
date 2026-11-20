import requests
import json

headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

with open('scripts/updated_member_classifier_v13.js', 'r', encoding='utf-8') as f:
    member_code = f.read()

with open('scripts/updated_format_update_reply.js', 'r', encoding='utf-8') as f:
    format_reply_code = f.read()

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
- Physical CRM Outlets:
  1. PFCC: Puchong, 57000 Selangor | Tel: 0173456789
  2. starville: Subang, 57000 Selangor | Tel: 1234567890
- When customer asks about Puchong or Selangor, point them directly to PFCC in Puchong!
- Call `Member MCP Tool` with tool_name='lookup_outlets' if needed.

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

updated_count = 0
for node in wf.get('nodes', []):
    name = node.get('name')
    if name == 'Instant Intent Classifier':
        node['parameters']['jsCode'] = member_code
        print('Updated Instant Intent Classifier')
        updated_count += 1
    elif name == 'Format Update Reply':
        node['parameters']['jsCode'] = format_reply_code
        print('Updated Format Update Reply')
        updated_count += 1
    elif name == 'Member Agent (WhatsApp)':
        node['parameters']['options']['systemMessage'] = member_prompt_update
        print('Updated Member Agent System Prompt')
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
    print('Successfully deployed v13 universal dynamic editability guard to n8n workflow!')
else:
    print('Error deploying:', put_res.text[:500])
