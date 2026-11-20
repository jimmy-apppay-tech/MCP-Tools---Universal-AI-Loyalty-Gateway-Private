import requests

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
r = requests.get(url, headers=headers)
wf = r.json()

target_node = None
for n in wf['nodes']:
    if 'Parse Media' in n['name']:
        target_node = n
        break

code = target_node['parameters']['jsCode']

old_regex = r'const ALLOWED_MEMBER_REGEX = /^\/api\/(?:v2\/)?(?:member_qr|stamp_card|voucher_photo|voucher_card)\/(\d{8,15})(?:_\d+)?\.(?:png|jpg)$/i;'
new_regex = r'const ALLOWED_MEMBER_REGEX = /^\/api\/(?:v2\/)?(?:member_qr|stamp_card|voucher_photo|voucher_card|voucher_pass)\/(\d{8,15})(?:_[a-zA-Z0-9_]+)?\.(?:png|jpg)$/i;'

if old_regex in code:
    target_node['parameters']['jsCode'] = code.replace(old_regex, new_regex, 1)
    payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    put_r = requests.put(url, headers=headers, json=payload)
    print('Updated Parse Media & Message! Status:', put_r.status_code)
else:
    print('old_regex not found in Parse Media & Message!')
