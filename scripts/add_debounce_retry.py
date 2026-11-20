import requests

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()
debounce_node = next(n for n in wf['nodes'] if n['name'] == 'Debounce Inbound Buffer')

# Add automatic retry and resilient timeout
debounce_node['retryOnFail'] = True
debounce_node['maxTries'] = 3
debounce_node['waitBetweenTries'] = 1500
debounce_node['onError'] = 'continueRegularOutput'

# Also ensure Check Member In CRM has retryOnFail
check_member_node = next((n for n in wf['nodes'] if n['name'] == 'Check Member In CRM'), None)
if check_member_node:
    check_member_node['retryOnFail'] = True
    check_member_node['maxTries'] = 3
    check_member_node['waitBetweenTries'] = 1500

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Updated Debounce Inbound Buffer with retryOnFail! Status:', res.status_code)
