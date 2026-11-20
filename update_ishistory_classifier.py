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

old_line = "const isHistory = isMember && hasWord('history', 'rekod', 'transaksi', 'transaction', 'topup history', 'spend history', 'point history', 'sejarah');"
new_line = "const isHistory = isMember && (/(?:\\b|_)(?:history|transact(?:ion|ions)?|transaksi|rekod|sejarah)(?:\\b|_)/i.test(rawNorm) || hasWord('history', 'rekod', 'transaksi', 'transaction', 'transactions', 'topup history', 'spend history', 'point history', 'sejarah'));"

if old_line in code:
    target_node['parameters']['jsCode'] = code.replace(old_line, new_line, 1)
    payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    put_r = requests.put(url, headers=headers, json=payload)
    print('Updated isHistory in Classifier! Status:', put_r.status_code)
else:
    print('old_line not found!')
