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

# 1. Update getOutletOpenBadge to NEVER return a fallback if operatingHoursStr is empty
idx_badge = code.find('const getOutletOpenBadge = (operatingHoursStr) => {')
idx_badge_end = code.find('const formatOutletCard =', idx_badge)

new_badge_fn = '''const getOutletOpenBadge = (operatingHoursStr) => {
  if (!operatingHoursStr) return null;
  
  // Malaysia Time (UTC+8)
  const now = new Date();
  const utc = now.getTime() + (now.getTimezoneOffset() * 60000);
  const myTime = new Date(utc + (3600000 * 8));
  const currentMinutes = myTime.getHours() * 60 + myTime.getMinutes();

  const m = operatingHoursStr.match(/(\\d{1,2})(?::(\\d{2}))?\\s*(AM|PM)?\\s*-\\s*(\\d{1,2})(?::(\\d{2}))?\\s*(AM|PM)?/i);
  if (!m) return "🕒 " + operatingHoursStr;

  let openH = parseInt(m[1], 10);
  let openM = m[2] ? parseInt(m[2], 10) : 0;
  let openAmpm = (m[3] || '').toUpperCase();

  let closeH = parseInt(m[4], 10);
  let closeM = m[5] ? parseInt(m[5], 10) : 0;
  let closeAmpm = (m[6] || '').toUpperCase();

  if (openAmpm === 'PM' && openH < 12) openH += 12;
  if (openAmpm === 'AM' && openH === 12) openH = 0;
  if (closeAmpm === 'PM' && closeH < 12) closeH += 12;
  if (closeAmpm === 'AM' && closeH === 12) closeH = 0;

  const openTotal = openH * 60 + openM;
  const closeTotal = closeH * 60 + closeM;

  const displayClose = (m[4] + ":" + (m[5] || '00') + " " + (closeAmpm || '')).trim();
  const displayOpen = (m[1] + ":" + (m[2] || '00') + " " + (openAmpm || '')).trim();

  if (currentMinutes >= openTotal && currentMinutes < closeTotal) {
    if (closeTotal - currentMinutes <= 45) {
      return "🟠 *Closing Soon* (Closes at " + displayClose + ")";
    }
    return "🟢 *Open Now* (Closes at " + displayClose + ")";
  } else {
    return "🔴 *Closed Now* (Opens at " + displayOpen + ")";
  }
};

'''

code = code[:idx_badge] + new_badge_fn + code[idx_badge_end:]

# 2. Update formatOutletCard: Only name, business hours, and maps link (if in CRM)
idx_card = code.find('const formatOutletCard = (o) => {')
idx_card_end = code.find('const formatGroupedFullOutletList =', idx_card)

new_card_fn = '''const formatOutletCard = (o) => {
  let card = "📍 *" + (o.outlet_name || 'Store') + "*";
  if (o.operating_hours) {
    const badge = getOutletOpenBadge(o.operating_hours);
    if (badge) card += "\\n" + badge;
  }
  if (o.google_maps_url) {
    card += "\\n🗺️ " + o.google_maps_url;
  }
  return card;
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
print('Updated classifier formatOutletCard to concise mode, status:', res.status_code)
