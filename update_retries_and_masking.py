import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

# 1. Update Check Member In CRM:
# Ensure maxTries is 3, waitBetweenTries is 1500, timeout is 15000
for n in wf['nodes']:
    if n['name'] == 'Check Member In CRM':
        n['retryOnFail'] = True
        n['maxTries'] = 3
        n['waitBetweenTries'] = 1500
        n['parameters']['options'] = n['parameters'].get('options', {})
        n['parameters']['options']['timeout'] = 15000
        print('Updated Check Member In CRM')

    # 2. Update Direct Register CRM Member:
    # Set retryOnFail: True, maxTries: 2, waitBetweenTries: 1500, timeout: 20000
    elif n['name'] == 'Direct Register CRM Member':
        n['retryOnFail'] = True
        n['maxTries'] = 2
        n['waitBetweenTries'] = 1500
        n['parameters']['options'] = n['parameters'].get('options', {})
        n['parameters']['options']['timeout'] = 20000
        print('Updated Direct Register CRM Member')

    # 3. Update Loyalty Concierge Agent:
    # Ensure continueRegularOutput is set so if LLM fails, it routes forward
    elif n['name'] == 'Loyalty Concierge Agent':
        n['onError'] = 'continueRegularOutput'
        print('Updated Loyalty Concierge Agent onError')

    # 4. Update Format System Error:
    # Make message warm and conversational (masking technical details)
    elif n['name'] == 'Format System Error':
        n['parameters']['assignments']['assignments'][0]['value'] = "We are currently experiencing a brief connection sync with our loyalty system. Please try again in just a moment, or reply *Menu* to see available options."
        print('Updated Format System Error message')

# 5. Save and reactivate workflow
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
