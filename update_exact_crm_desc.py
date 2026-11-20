import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = res.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

target_block = """        fastOutput = `🎟️ *${vTitle}* (${vVal})\\n` +
          `• Code: *${foundVoucher.code || vCode}*\\n` +
          `• Expiry: *${vExp}*${minSpendText}\\n\\n` +
          `📋 *Terms & Conditions:*\\n` +
          `• Valid for in-store redemption across all participating Oasis outlets.\\n` +
          `• Present your digital pass or QR at cashier counter before checkout.\\n` +
          `• Cannot be exchanged for physical cash. One voucher per transaction.`;"""

new_block = """        let descBlock = '';
        if (foundVoucher.description && foundVoucher.description.trim()) {
          descBlock += `\\n\\n📝 *Description:*\\n${foundVoucher.description.trim()}`;
        }
        if (foundVoucher.terms && foundVoucher.terms.trim()) {
          descBlock += `\\n\\n📋 *Terms & Conditions:*\\n${foundVoucher.terms.trim()}`;
        }

        fastOutput = `🎟️ *${vTitle}* (${vVal})\\n` +
          `• Code: *${foundVoucher.code || vCode}*\\n` +
          `• Expiry: *${vExp}*${minSpendText}${descBlock}`;"""

if target_block in code:
    code = code.replace(target_block, new_block, 1)
    print("Successfully replaced hardcoded terms with CRM description!")
else:
    print("target_block NOT found!")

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
