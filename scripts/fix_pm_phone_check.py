import os
import requests, re

api_key = os.getenv("N8N_API_KEY", "")
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
code = pm['parameters']['jsCode']

pattern = r'const isFromPhoneCheck =.*?;'
replacement = '''const phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};
const isFromPhoneCheck = ($json.nodeSource === 'phone_check_action') || 
                         ($json.is_available !== undefined && phoneCheckInput.isPhoneAvailabilityCheck === true) ||
                         (phoneCheckInput.isPhoneAvailabilityCheck === true && phoneCheckInput.phoneToCheck);'''

code = re.sub(pattern, replacement, code, count=1)

code = code.replace(
    "const checkedPhone = String($json.phoneToCheck || '').trim();",
    "const checkedPhone = String($json.phoneToCheck || phoneCheckInput.phoneToCheck || $json.contact || '').trim();"
)
code = code.replace(
    "const nextPrompt = $json.nextFieldPrompt || 'What is your gender? (Please reply *Male* or *Female*)';",
    "const nextPrompt = $json.nextFieldPrompt || phoneCheckInput.nextFieldPrompt || 'What is your gender? (Please reply *Male* or *Female*)';"
)

pm['parameters']['jsCode'] = code
clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Updated Parse Media & Message status:', res.status_code)
