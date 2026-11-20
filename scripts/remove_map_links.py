import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# 1. Clean formatOutletCard: strictly show only what is in CRM (Name, Badge/Hours, Address, Phone)
old_card = """const formatOutletCard = (o) => {
  const badge = getOutletOpenBadge(o.operating_hours);
  const mapsUrl = o.google_maps_url || (o.latitude && o.longitude ? `https://maps.google.com/?q=${o.latitude},${o.longitude}` : `https://maps.google.com/?q=${encodeURIComponent(o.outlet_name)}`);
  const wazeUrl = (o.latitude && o.longitude) ? `https://waze.com/ul?ll=${o.latitude},${o.longitude}&navigate=yes` : null;
  
  let card = `📍 *${o.outlet_name}*
${badge}
🏠 ${o.address || o.city || 'Malaysia'}`;
  if (o.contact_number) card += `
📞 ${o.contact_number}`;
  card += `
🗺️ [Google Maps](${mapsUrl})`;
  if (wazeUrl) card += ` | [Waze](${wazeUrl})`;
  return card;
};"""

new_card = """const formatOutletCard = (o) => {
  const badge = getOutletOpenBadge(o.operating_hours);
  let card = `📍 *${o.outlet_name}*\n${badge}\n🏠 ${o.address || o.city || 'Malaysia'}`;
  if (o.contact_number) card += `\n📞 ${o.contact_number}`;
  return card;
};"""

js = js.replace(old_card, new_card)

# 2. Clean live location topBubble: remove Google maps link
old_topBubble = """        const top = nearest[0];
        const mapsLink = top.google_maps_url || `https://maps.google.com/?q=${top.latitude},${top.longitude}`;
        const topBubble = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}\\n\\n🗺️ [Open Directions in Google Maps](${mapsLink})`;"""

new_topBubble = """        const top = nearest[0];
        const topBubble = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;"""

js = js.replace(old_topBubble, new_topBubble)

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
