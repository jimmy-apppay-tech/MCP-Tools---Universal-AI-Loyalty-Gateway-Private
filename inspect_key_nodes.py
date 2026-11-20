import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for n in wf.get('nodes', []):
    name = n.get('name')
    if name in ['Format System Error', 'Loyalty Concierge Agent', 'Loyalty MCP Tool', 'Check Member In CRM', 'Send WhatsApp Reply', 'Parse Media & Message']:
        print(f"=== Node: {name} ===")
        print(json.dumps(n, indent=2))
