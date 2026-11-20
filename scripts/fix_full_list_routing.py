import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# Fix 1: Make isOutlet true whenever isAllListRequest is true
old_outlet_def = """const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);
const isOutlet = isLiveLocation ||
  /(?:\\b|_)(?:outlet|outlets|oitlet|oitlets|oulet|oulets|store|stores|branch|branches|location|locations|located|cawangan|kedai|nearest|terdekat|nearby|alamat|address)(?:\\b|_)/i.test(rawNorm) ||
  /where\\s+(?:are|is)\\s+(?:you|your|the|oasis)|where\\s+to\\s+find/i.test(rawNorm) ||
  hasWord(
    'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
    'store', 'stores', 'branch', 'branches', 'location', 'locations', 'located',
    'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
  );"""

new_outlet_def = """const isAllListRequest = hasWord('full list', 'whole list', 'all outlets', 'all branches', 'all stores', 'semua cawangan', 'senarai cawangan', 'view all', 'show all', 'list all') || (norm === 'all' || norm === 'full list' || norm === 'list' || norm === 'semua' || rawNorm.includes('full list') || rawNorm.includes('all outlets') || rawNorm.includes('all branch'));

const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);
const isOutlet = isLiveLocation || isAllListRequest ||
  /(?:\\b|_)(?:outlet|outlets|oitlet|oitlets|oulet|oulets|store|stores|branch|branches|location|locations|located|cawangan|kedai|nearest|terdekat|nearby|alamat|address)(?:\\b|_)/i.test(rawNorm) ||
  /where\\s+(?:are|is)\\s+(?:you|your|the|oasis)|where\\s+to\\s+find/i.test(rawNorm) ||
  hasWord(
    'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
    'store', 'stores', 'branch', 'branches', 'location', 'locations', 'located',
    'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
  );"""

# Replace isAllListRequest duplicate if needed
js = js.replace(old_outlet_def, new_outlet_def)
js = js.replace("const isAllListRequest = hasWord('full list', 'whole list', 'all outlets', 'all branches', 'all stores', 'semua cawangan', 'senarai cawangan', 'view all', 'show all', 'list all') || (norm === 'all' || norm === 'full list' || norm === 'list' || norm === 'semua');\n", "")

# Fix 2: Also add standalone check for isAllListRequest right before OUTLETS
old_outlet_branch = "  // OUTLETS & LIVE GPS LOCATION\n  else if (isOutlet) {"
new_outlet_branch = "  // OUTLETS & LIVE GPS LOCATION\n  else if (isOutlet || isAllListRequest) {"
js = js.replace(old_outlet_branch, new_outlet_branch)

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
