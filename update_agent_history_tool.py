import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

# 1. Update Loyalty MCP Tool allowed list
for n in wf.get('nodes', []):
    if n.get('name') == 'Loyalty MCP Tool':
        old_body = n['parameters']['jsonBody']
        new_body = old_body.replace(
            "['lookup_outlets', 'explore_offers_and_faq', 'list_available_vouchers']",
            "['lookup_outlets', 'explore_offers_and_faq', 'list_available_vouchers', 'member_get_history']"
        ).replace(
            "lookup_outlets, explore_offers_and_faq, list_available_vouchers",
            "lookup_outlets, explore_offers_and_faq, list_available_vouchers, member_get_history"
        )
        n['parameters']['jsonBody'] = new_body
        print('Updated Loyalty MCP Tool jsonBody')

    # 2. Update Loyalty Concierge Agent prompt and instructions
    elif n.get('name') == 'Loyalty Concierge Agent':
        # Add Live Balance to prompt
        old_text = n['parameters']['text']
        if 'Live Balance:' not in old_text:
            n['parameters']['text'] = old_text.replace(
                "Live Points: {{ $json.point_balance ?? $('Check Member In CRM').item.json.point_balance ?? 0 }}",
                "Live Points: {{ $json.point_balance ?? $('Check Member In CRM').item.json.point_balance ?? 0 }}\nLive Balance: {{ $('Check Member In CRM').item.json.wallet_balance_formatted || ('RM ' + ($('Check Member In CRM').item.json.wallet_balance || '0.00')) }}"
            )
            print('Updated Loyalty Concierge Agent text parameter with Live Balance')
        
        # Add tool instruction in systemMessage
        sys_msg = n['parameters']['options']['systemMessage']
        if 'member_get_history' not in sys_msg:
            sys_msg = sys_msg.replace(
                "- VOUCHERS: Call `Loyalty MCP Tool` with tool_name='list_available_vouchers'.",
                "- VOUCHERS: Call `Loyalty MCP Tool` with tool_name='list_available_vouchers'.\n- TRANSACTIONS / TOPUPS / LEDGER / POINT HISTORY: Call `Loyalty MCP Tool` with tool_name='member_get_history' and tool_args={'user_id': Customer Phone, 'type': 'all', 'limit': 5}."
            )
            n['parameters']['options']['systemMessage'] = sys_msg
            print('Updated Loyalty Concierge Agent systemMessage with member_get_history instruction')

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Save status:', res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print('Activate status:', act.status_code)
