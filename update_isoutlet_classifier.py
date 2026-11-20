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

# 1. Broaden isOutlet pattern
old_is_outlet = """const isOutlet = isLiveLocation || hasWord(
  'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
  'store', 'stores', 'branch', 'branches', 'location', 'locations',
  'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
);"""

new_is_outlet = """const isOutlet = isLiveLocation ||
  /(?:\\b|_)(?:outlet|outlets|oitlet|oitlets|oulet|oulets|store|stores|branch|branches|location|locations|located|cawangan|kedai|nearest|terdekat|nearby|alamat|address)(?:\\b|_)/i.test(rawNorm) ||
  /where\\s+(?:are|is)\\s+(?:you|your|the|oasis)|where\\s+to\\s+find/i.test(rawNorm) ||
  hasWord(
    'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
    'store', 'stores', 'branch', 'branches', 'location', 'locations', 'located',
    'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
  );"""

# 2. Improve the fallback outlet prompt
old_fallback = """        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        fastOutput = `Which *State* or *City* are you looking for? (e.g. Selangor, Puchong) — or share your 📍 *Location* to find the nearest outlet!`;
        isFastPath = true;"""

new_fallback = """        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        const availableStates = Array.from(new Set(crmOutlets.map(o => o.state).filter(Boolean))).slice(0, 5).join(', ');
        fastOutput = `We have branches across *${availableStates}*! 📍\\n\\nWhich *City* or *State* are you looking for? (e.g. *Puchong*, *Subang*) — or tap 📎 ➡️ 📍 *Share Location* to find the nearest outlet instantly!`;
        isFastPath = true;"""

if old_is_outlet in code and old_fallback in code:
    code = code.replace(old_is_outlet, new_is_outlet, 1)
    code = code.replace(old_fallback, new_fallback, 1)
    target_node['parameters']['jsCode'] = code
    payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    put_r = requests.put(url, headers=headers, json=payload)
    print('Updated isOutlet in Classifier! Status:', put_r.status_code)
else:
    print('Target code blocks not found! old_is_outlet:', old_is_outlet in code, 'old_fallback:', old_fallback in code)
