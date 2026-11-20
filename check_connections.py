import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for name in ['Route: Member or Guest?', 'Format System Error', 'Loyalty Concierge Agent', 'Send WhatsApp Reply']:
    for src, targets in wf.get('connections', {}).items():
        if src == name:
            print(f"Connections FROM {src}: {json.dumps(targets, indent=2)}")
