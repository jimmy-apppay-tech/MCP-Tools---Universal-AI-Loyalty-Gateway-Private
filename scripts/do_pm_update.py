import os
import requests

api_key = os.getenv("N8N_API_KEY", "")
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
lines = pm['parameters']['jsCode'].split('\n')

new_lines = [
    "const phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};",
    "const isFromPhoneCheck = ($json.nodeSource === 'phone_check_action') || ",
    "                         ($json.is_available !== undefined && phoneCheckInput.isPhoneAvailabilityCheck === true) ||",
    "                         (phoneCheckInput.isPhoneAvailabilityCheck === true && Boolean(phoneCheckInput.phoneToCheck));"
]

lines = lines[:15] + new_lines + lines[17:]
pm['parameters']['jsCode'] = '\n'.join(lines)

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Live update status:', res.status_code)
