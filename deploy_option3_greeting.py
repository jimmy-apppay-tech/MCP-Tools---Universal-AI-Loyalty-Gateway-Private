with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace guest greeting with Option 3
old_greeting = "      : `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]Would you like to register as our member? Reply *Sign up* to unlock welcome rewards and start earning points! 🎁✨\\n\\nOr feel free to ask about our store locations or today's deals! 😊`;"

new_greeting = "      : `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today?\\n\\n_(P.S. If you're new here, reply *Sign up* for a welcome treat! 🎁)_`;"

assert old_greeting in text, "old_greeting not found!"
text = text.replace(old_greeting, new_greeting, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated guest greeting to Option 3 in clf_code_current.js!")

# Deploy to n8n workflow
import requests, re
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    t = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', t)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for node in wf.get('nodes', []):
    if node.get('name') == 'Unified Intent & Registration Classifier':
        node['parameters']['jsCode'] = text
        print('Injected updated classifier code into workflow node')
        break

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
