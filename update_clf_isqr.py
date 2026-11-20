import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# Replace isQR definition in clf
old_isqr = '''const isQR = ok && !isStamp && (
  norm === 'qr' || norm === 'qr code' || norm === 'pass' || norm === 'card' || norm === 'kad' || norm === 'where card' || norm === 'where is my card' ||
  norm === 'barcode' || norm === 'kad ahli' || norm === '二维码' || norm === '会员卡'
);'''

new_isqr = '''const isQR = ok && !isStamp && (
  norm === 'qr' || norm === 'qr code' || norm === 'pass' || norm === 'card' || norm === 'kad' || norm === 'where card' || norm === 'where is my card' ||
  norm === 'barcode' || norm === 'kad ahli' || norm === '二维码' || norm === '会员卡' ||
  /(?:^|\s)(?:qr|member\s*card|kad\s*ahli|pass|barcode)(?:\s|$)/i.test(rawNorm)
);'''

if old_isqr in code:
    clf['parameters']['jsCode'] = code.replace(old_isqr, new_isqr)
    print("Found and replaced isQR in Classifier!")
    clean_payload = {
        'name': wf.get('name'),
        'nodes': wf.get('nodes'),
        'connections': wf.get('connections'),
        'settings': wf.get('settings')
    }
    res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
    print("PUT status:", res.status_code)
    act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
    print("Activate status:", act.status_code)
else:
    print("old_isqr pattern NOT found!")
