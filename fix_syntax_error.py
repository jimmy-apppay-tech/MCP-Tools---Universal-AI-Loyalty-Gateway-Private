import requests
import json
import re

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = res.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# Target the lines around isUseNow
target_str = """const isDescVoucher = interactiveId.startsWith('desc_voucher_');
const isUseNow = (!isDescVoucher && (interactiveId.startsWith('use_voucher') || (ok && !isStamp && (
  norm === 'use now' || norm === 'use' || norm === 'redeem' || norm === 'guna' || norm === 'tebus' ||
  hasWord('use now', 'redeem voucher', 'tebus baucar', 'guna baucar')
)));"""

replacement_str = """const isDescVoucher = interactiveId.startsWith('desc_voucher_');
const isUseNow = !isDescVoucher && (interactiveId.startsWith('use_voucher') || (ok && !isStamp && (
  norm === 'use now' || norm === 'use' || norm === 'redeem' || norm === 'guna' || norm === 'tebus' ||
  hasWord('use now', 'redeem voucher', 'tebus baucar', 'guna baucar')
)));"""

if target_str in code:
    code = code.replace(target_str, replacement_str, 1)
    print("Found and replaced target_str!")
else:
    print("target_str NOT found, checking with regex or looser match...")
    # Let's do regex
    pattern = r"const isDescVoucher = interactiveId\.startsWith\('desc_voucher_'\);\s*const isUseNow = \(!isDescVoucher && \(interactiveId\.startsWith\('use_voucher'\) \|\| \(ok && !isStamp && \(\s*norm === 'use now' \|\| norm === 'use' \|\| norm === 'redeem' \|\| norm === 'guna' \|\| norm === 'tebus' \|\|\s*hasWord\('use now', 'redeem voucher', 'tebus baucar', 'guna baucar'\)\s*\)\)\);"
    if re.search(pattern, code):
        code = re.sub(pattern, replacement_str, code, count=1)
        print("Replaced via regex!")
    else:
        print("Regex match failed too!")

clf['parameters']['jsCode'] = code

# Save for verification
with open('fixed_classifier.js', 'w', encoding='utf-8') as f:
    f.write(code)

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
