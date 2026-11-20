import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

target_node = None
for n in wf.get('nodes', []):
    if n['name'] == 'Direct Register CRM Member':
        target_node = n
        break

if not target_node:
    print("Error: Direct Register CRM Member node not found!")
    exit(1)

# Correct n8n expression that serializes to valid JSON
target_node['parameters']['jsonBody'] = "={{ JSON.stringify({\n  tool: 'manage_member_account',\n  nodeSource: 'direct_crm_action',\n  args: Object.assign({}, $json.registrationData || {}, { sender_phone: $json.phone || $('Extract Dynamic User').item.json.senderPhone })\n}) }}"

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

r = requests.put(url, headers=headers, json=clean_payload)
print("PUT status:", r.status_code)
if r.status_code == 200:
    act = requests.post(f"{url}/activate", headers=headers)
    print("Activate status:", act.status_code)
    print("Direct Register CRM Member jsonBody successfully updated and activated!")
