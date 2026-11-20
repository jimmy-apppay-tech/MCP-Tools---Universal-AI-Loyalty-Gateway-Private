import re
import requests

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

new_prompt_code = 'const promptText = `🔒 For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in chat.\\n\\n📝 Please submit your official change request through our *Feedback Form*:\\n👉 https://oasis.member.app360.my/tabs/feedback`;'

for n in clean_payload['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        lines = n['parameters']['jsCode'].splitlines()
        replaced = 0
        for i, l in enumerate(lines):
            if 'For account security, your *${matchedLocked.name}*' in l:
                lines[i] = '        ' + new_prompt_code
                replaced += 1
            if '(Form #113)' in l:
                lines[i] = l.replace('(Form #113)', '')
            if '(FORM ID 113)' in l:
                lines[i] = l.replace('(FORM ID 113)', '')
        print('Lines replaced:', replaced)
        n['parameters']['jsCode'] = '\n'.join(lines)

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
