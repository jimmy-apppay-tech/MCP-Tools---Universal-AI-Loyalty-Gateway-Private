import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        code = n['parameters']['jsCode']
        break

idx_card = code.find('const formatOutletCard = (o) => {')
idx_card_end = code.find('const formatGroupedFullOutletList =', idx_card)

# Option B: Bullet format with Outlet Name, Address, and Business Hours (if in CRM). No Map Link.
new_card_fn = '''const formatOutletCard = (o) => {
  let line = "• *" + (o.outlet_name || 'Store') + "*";
  const addr = (o.address || [o.city, o.state].filter(Boolean).join(', ') || '').trim();
  if (addr) {
    line += " — " + addr;
  }
  if (o.operating_hours) {
    line += " (" + o.operating_hours + ")";
  }
  return line;
};

'''

code = code[:idx_card] + new_card_fn + code[idx_card_end:]

for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        n['parameters']['jsCode'] = code

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put(url, headers=headers, json=payload)
print('Updated formatOutletCard to Option B (bullets, address, hours, no map link), status:', res.status_code)
