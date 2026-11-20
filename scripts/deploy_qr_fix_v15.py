import requests
import json

headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

with open('scripts/updated_member_classifier_v14.js', 'r', encoding='utf-8') as f:
    member_code = f.read()

with open('scripts/updated_parse_media_v15.js', 'r', encoding='utf-8') as f:
    parse_media_code = f.read()

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
res = requests.get(url, headers=headers)
wf = res.json()

updated_count = 0
for node in wf.get('nodes', []):
    name = node.get('name')
    if name == 'Instant Intent Classifier':
        node['parameters']['jsCode'] = member_code
        print('Updated Instant Intent Classifier with ID_NameSlug QR')
        updated_count += 1
    elif name == 'Parse Media & Message':
        node['parameters']['jsCode'] = parse_media_code
        print('Updated Parse Media & Message with bulletproof string-based media interception')
        updated_count += 1

print(f"Total nodes updated: {updated_count}")

put_payload = {
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings', {})
}

put_res = requests.put(url, json=put_payload, headers=headers)
print('PUT Status Code:', put_res.status_code)
if put_res.status_code == 200:
    print('Successfully deployed QR Pass & Parse Media fix to n8n!')
else:
    print('Error deploying:', put_res.text[:500])
