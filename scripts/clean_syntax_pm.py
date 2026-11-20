import requests

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
lines = pm['parameters']['jsCode'].split('\n')

# Check lines around 16-24
for i, l in enumerate(lines[14:25]):
    print(f'{i+15}: {l}')

# Clean up lines 15 through 22 (0-indexed)
cleaned_block = [
    "const phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};",
    "const isFromPhoneCheck = ($json.nodeSource === 'phone_check_action') || ",
    "                         ($json.is_available !== undefined && phoneCheckInput.isPhoneAvailabilityCheck === true) ||",
    "                         (phoneCheckInput.isPhoneAvailabilityCheck === true && Boolean(phoneCheckInput.phoneToCheck));"
]

lines = lines[:15] + cleaned_block + lines[22:]
pm['parameters']['jsCode'] = '\n'.join(lines)

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Fixed syntax status:', res.status_code)
