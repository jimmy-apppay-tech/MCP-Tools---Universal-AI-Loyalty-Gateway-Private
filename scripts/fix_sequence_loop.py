import requests
import json

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

# Nodes:
# 1. Parse Media & Message -> Loop Over Bubbles
# 2. Loop Over Bubbles output 1 (loop body) -> Has QR Media?
# 3. Has QR Media?:
#    True (output 0) -> Send WhatsApp QR Image
#    False (output 1) -> Send WhatsApp Reply
# 4. Send WhatsApp QR Image -> Wait 1s
# 5. Send WhatsApp Reply -> Wait 1s
# 6. Wait 1s -> Loop Over Bubbles (recurse)

wf['connections']['Parse Media & Message'] = {
    'main': [[{'node': 'Loop Over Bubbles', 'type': 'main', 'index': 0}]]
}

wf['connections']['Loop Over Bubbles'] = {
    'main': [
        [], # done output
        [{'node': 'Has QR Media?', 'type': 'main', 'index': 0}] # loop output
    ]
}

wf['connections']['Has QR Media?'] = {
    'main': [
        [{'node': 'Send WhatsApp QR Image', 'type': 'main', 'index': 0}], # true: media
        [{'node': 'Send WhatsApp Reply', 'type': 'main', 'index': 0}]     # false: text
    ]
}

wf['connections']['Send WhatsApp QR Image'] = {
    'main': [[{'node': 'Wait 1s', 'type': 'main', 'index': 0}]]
}

wf['connections']['Send WhatsApp Reply'] = {
    'main': [[{'node': 'Wait 1s', 'type': 'main', 'index': 0}]]
}

wf['connections']['Wait 1s'] = {
    'main': [[{'node': 'Loop Over Bubbles', 'type': 'main', 'index': 0}]]
}

# Reposition nodes cleanly for canvas UI
for n in wf['nodes']:
    if n['name'] == 'Parse Media & Message':
        n['position'] = [78744, 21440]
    elif n['name'] == 'Loop Over Bubbles':
        n['position'] = [78990, 21440]
    elif n['name'] == 'Has QR Media?':
        n['position'] = [79210, 21440]
    elif n['name'] == 'Send WhatsApp QR Image':
        n['position'] = [79450, 21340]
    elif n['name'] == 'Send WhatsApp Reply':
        n['position'] = [79450, 21540]
    elif n['name'] == 'Wait 1s':
        n['position'] = [79690, 21440]

update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print('Workflow sequential routing update status:', res_put.status_code)
