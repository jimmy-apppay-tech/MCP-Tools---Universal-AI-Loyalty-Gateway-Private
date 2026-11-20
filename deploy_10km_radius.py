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

# 1. Add findOutletsWithRadius helper function after findMatchingOutlets
idx_target = code.find('// ============================================================================\n// DYNAMIC REGISTRATION SCHEMA ENGINE')

radius_fn = '''// Find outlets matching keyword, and if legitimate coordinates exist, expand within a 10 km radius!
const findOutletsWithRadius = (queryText, radiusKm = 10) => {
  const direct = findMatchingOutlets(queryText);
  if (direct.length === 0) return [];

  // Find any direct match that has valid Malaysian geographic coordinates
  const anchorWithCoord = direct.find(o => {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    return !isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5;
  });

  // If no direct matches have valid coordinates, return just the text/keyword direct matches
  if (!anchorWithCoord) {
    return direct;
  }

  const anchorLat = parseFloat(anchorWithCoord.latitude);
  const anchorLon = parseFloat(anchorWithCoord.longitude);

  const matchedIds = new Set(direct.map(o => o.outlet_id));
  const nearbyOutlets = [];

  for (const o of crmOutlets) {
    if (matchedIds.has(o.outlet_id)) continue;
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5) {
      const dist = calculateDistanceKm(anchorLat, anchorLon, lat, lon);
      if (dist <= radiusKm) {
        nearbyOutlets.push({
          ...o,
          distanceKm: dist
        });
      }
    }
  }

  nearbyOutlets.sort((a, b) => a.distanceKm - b.distanceKm);
  return [...direct, ...nearbyOutlets];
};

'''

code = code[:idx_target] + radius_fn + code[idx_target:]

# 2. Update directMatches to use findOutletsWithRadius
code = code.replace(
    'const directMatches = findMatchingOutlets(userText);',
    'const directMatches = findOutletsWithRadius(userText, 10);'
)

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
print('Updated classifier with 10 km coordinate radius logic, status:', res.status_code)
