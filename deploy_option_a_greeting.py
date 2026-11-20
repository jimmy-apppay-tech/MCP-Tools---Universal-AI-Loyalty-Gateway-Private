import requests

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
r = requests.get(url, headers=headers)
wf = r.json()

target_node = None
for n in wf['nodes']:
    if 'Classifier' in n['name']:
        target_node = n
        break

code = target_node['parameters']['jsCode']

old_part = ": `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today?\\n\\n_(P.S. If you're new here, reply *Sign up* for a welcome treat! 🎁)_`;"
new_part = ": `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today? Whether you're looking for our menu, branch locations, or today's specials, just let me know! 😊\\n\\n_(P.S. If you'd like to join our membership for a welcome treat, reply *Sign up* anytime! 🎁)_`;"

if old_part in code:
    target_node['parameters']['jsCode'] = code.replace(old_part, new_part, 1)
    payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    put_r = requests.put(url, headers=headers, json=payload)
    print('Updated greeting Option A! Status:', put_r.status_code)
else:
    print('old_part not found!')
