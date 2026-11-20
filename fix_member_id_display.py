with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update memberId fallback:
old_mid = '''const memberId = checkCRM.member_id || phone;'''
new_mid = '''const memberId = checkCRM.user_id || checkCRM.member_id || phone;'''

assert old_mid in code, "old_mid not found!"
code = code.replace(old_mid, new_mid, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(code)

print("Updated memberId definition in classifier!")

# Deploy to n8n
import requests, re
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for node in wf.get('nodes', []):
    if node.get('name') == 'Unified Intent & Registration Classifier':
        node['parameters']['jsCode'] = code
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
