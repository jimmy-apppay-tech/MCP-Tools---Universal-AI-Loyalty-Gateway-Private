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

idx_start = code.find('const findMatchingOutlets = (queryText) => {')
idx_end = code.find('// Find outlets matching keyword, and if legitimate coordinates exist', idx_start)

new_matcher = '''const findMatchingOutlets = (queryText) => {
  const clean = queryText.toLowerCase().replace(/[^\\p{L}\\p{N}\\s]/gu, ' ');
  const rawTokens = clean.split(/\\s+/).filter(w => !LOCATION_STOP_WORDS.has(w));
  
  // Expand common short abbreviations (KL -> kuala lumpur, PJ -> petaling jaya, JB -> johor)
  const tokens = [];
  for (const w of rawTokens) {
    if (w === 'kl') {
      tokens.push('kuala lumpur', 'kl');
    } else if (w === 'pj') {
      tokens.push('petaling jaya', 'pj');
    } else if (w === 'jb') {
      tokens.push('johor bahru', 'johor', 'jb');
    } else if (w.length >= 3) {
      tokens.push(w);
    }
  }

  if (tokens.length === 0) return [];

  return crmOutlets.filter(o => {
    const c = String(o.city || '').toLowerCase();
    const s = String(o.state || '').toLowerCase();
    const n = String(o.outlet_name || '').toLowerCase();
    const a = String(o.address || '').toLowerCase();

    return tokens.some(t => {
      if (c && (c.includes(t) || t.includes(c))) return true;
      if (s && (s.includes(t) || t.includes(s))) return true;
      if (n && (n.includes(t) || t.includes(n))) return true;
      const addrWords = a.replace(/[^\\p{L}\\p{N}\\s]/gu, ' ').split(/\\s+/);
      if (addrWords.some(aw => aw === t && !LOCATION_STOP_WORDS.has(aw))) return true;
      return false;
    });
  });
};

'''

code = code[:idx_start] + new_matcher + code[idx_end:]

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
print('Updated findMatchingOutlets to support 2-letter tokens like KL, PJ, JB. Status:', res.status_code)
