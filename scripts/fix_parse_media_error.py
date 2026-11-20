import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

target_node = None
for n in wf.get('nodes', []):
    if n.get('name') == 'Parse Media & Message':
        target_node = n
        break

if not target_node:
    print("Error: Could not find Parse Media & Message node!")
    exit(1)

code = target_node['parameters']['jsCode']

old_line = "const phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};"
new_line = """let phoneCheckInput = {};
try {
  phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};
} catch (_e) {
  phoneCheckInput = {};
}"""

if old_line not in code:
    print("Error: old_line not found in Parse Media & Message code!")
else:
    code = code.replace(old_line, new_line, 1)
    target_node['parameters']['jsCode'] = code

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
        print("Successfully guarded phoneCheckInput in Parse Media & Message node!")
