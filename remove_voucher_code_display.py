import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = res.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# 1. Occurrence 1: Carousel card body text
target1 = "text: `🎟️ *${vTitle}* (${vVal})\\nCode: *${vCode}*\\nExpires: ${vExpFull}`"
repl1 = "text: `🎟️ *${vTitle}* (${vVal})\\nExpires: ${vExpFull}`"
if target1 in code:
    code = code.replace(target1, repl1, 1)
    print("Replaced target1 (Carousel card body)!")
else:
    print("target1 NOT found!")

# 2. Occurrence 2: Description Fast-Path
target2 = "fastOutput = `🎟️ *${vTitle}* (${vVal})\\n` +\n          `• Code: *${foundVoucher.code || vCode}*\\n` +\n          `• Expiry: *${vExp}*${minSpendText}${descBlock}`;"
repl2 = "fastOutput = `🎟️ *${vTitle}* (${vVal})\\n` +\n          `• Expiry: *${vExp}*${minSpendText}${descBlock}`;"
if target2 in code:
    code = code.replace(target2, repl2, 1)
    print("Replaced target2 (Description Fast-Path)!")
else:
    print("target2 NOT found!")

# 3. Occurrence 3: Single voucher card body text
target3 = "text: `🎟️ *${vTitle}* (${vVal})\\nCode: *${vCode}*\\nExpires: ${vExp}`"
repl3 = "text: `🎟️ *${vTitle}* (${vVal})\\nExpires: ${vExp}`"
if target3 in code:
    code = code.replace(target3, repl3, 1)
    print("Replaced target3 (Single voucher card body)!")
else:
    print("target3 NOT found!")

clf['parameters']['jsCode'] = code

clean_payload = {
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
}
put_res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('PUT status:', put_res.status_code)
act_res = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print('Activate status:', act_res.status_code)
