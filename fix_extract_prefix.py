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

# Update tryExtractFieldAndValue regex to allow flexible conversational prefixes like "i want to", "please", etc.
old_extract_fn = """function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:change|update|edit|set|tukar|kemaskini)\\s+(?:my\\s+)?(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s+(?:to|ke|jadi|as|=)\\s+(.+)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: m1[2].trim() };
  }
  const m2 = text.match(/^(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s*(?:to|ke|jadi|as|=|:)\\s+(.+)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: m2[2].trim() };
  }
  return null;
}"""

new_extract_fn = """function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:i\\s+(?:want|would\\s+like)\\s+to\\s+|please\\s+)?(?:change|update|edit|set|tukar|kemaskini)\\s+(?:my\\s+)?(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s+(?:to|ke|jadi|as|=)\\s+(.+)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: m1[2].trim() };
  }
  const m2 = text.match(/^(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s*(?:to|ke|jadi|as|=|:)\\s+(.+)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: m2[2].trim() };
  }
  return null;
}"""

assert old_extract_fn in code, "old_extract_fn not found"
code = code.replace(old_extract_fn, new_extract_fn, 1)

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
print('Updated tryExtractFieldAndValue with flexible conversational prefixes, status:', res.status_code)
