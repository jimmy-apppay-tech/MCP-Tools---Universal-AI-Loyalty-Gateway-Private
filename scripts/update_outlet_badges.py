import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# 1. Add getOutletOpenStatus helper function right before formatGroupedFullOutletList
status_helper = """// Check current opening status (🟢 Open Now, 🟠 Closing Soon, 🔴 Closed)
const getOutletOpenBadge = (operatingHoursStr) => {
  if (!operatingHoursStr) return '🟢 *Open Today* (10:00 AM - 10:00 PM)';
  
  // Malaysia Time (UTC+8)
  const now = new Date();
  const utc = now.getTime() + (now.getTimezoneOffset() * 60000);
  const myTime = new Date(utc + (3600000 * 8));
  const currentMinutes = myTime.getHours() * 60 + myTime.getMinutes();
  
  // Try parsing formats like "10:00 AM - 10:00 PM" or "10:00 - 22:00"
  const m = operatingHoursStr.match(/(\\d{1,2})(?::(\\d{2}))?\\s*(AM|PM)?\\s*-\\s*(\\d{1,2})(?::(\\d{2}))?\\s*(AM|PM)?/i);
  if (!m) return `🟢 *Open Today* (${operatingHoursStr})`;
  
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
  
  const displayClose = `${m[4]}:${(m[5] || '00')} ${closeAmpm || ''}`.trim();
  const displayOpen = `${m[1]}:${(m[2] || '00')} ${openAmpm || ''}`.trim();
  
  if (currentMinutes >= openTotal && currentMinutes < closeTotal) {
    if (closeTotal - currentMinutes <= 45) {
      return `🟠 *Closing Soon* (Closes at ${displayClose})`;
    }
    return `🟢 *Open Now* (Closes at ${displayClose})`;
  } else {
    return `🔴 *Closed Now* (Opens at ${displayOpen})`;
  }
};

const formatOutletCard = (o) => {
  const badge = getOutletOpenBadge(o.operating_hours);
  const mapsUrl = o.google_maps_url || (o.latitude && o.longitude ? `https://maps.google.com/?q=${o.latitude},${o.longitude}` : `https://maps.google.com/?q=${encodeURIComponent(o.outlet_name)}`);
  const wazeUrl = (o.latitude && o.longitude) ? `https://waze.com/ul?ll=${o.latitude},${o.longitude}&navigate=yes` : null;
  
  let card = `📍 *${o.outlet_name}*\n${badge}\n🏠 ${o.address || o.city || 'Malaysia'}`;
  if (o.contact_number) card += `\n📞 ${o.contact_number}`;
  card += `\n🗺️ [Google Maps](${mapsUrl})`;
  if (wazeUrl) card += ` | [Waze](${wazeUrl})`;
  return card;
};

const formatGroupedFullOutletList = () => {"""

js = js.replace("const formatGroupedFullOutletList = () => {", status_helper)

# 2. Update formatGroupedFullOutletList to use getOutletOpenBadge
old_loop = """      for (const o of outlets) {
        text += `    - ${o.outlet_name}\\n`;
      }"""
new_loop = """      for (const o of outlets) {
        const badge = getOutletOpenBadge(o.operating_hours);
        text += `    • *${o.outlet_name}* — ${badge}\\n`;
      }"""
js = js.replace(old_loop, new_loop)

# 3. Update outlet card rendering in directMatches
old_direct = """        const list = directMatches.map(o => {
          const hrs = o.operating_hours || '10:00 AM - 10:00 PM Daily';
          return `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\\n${o.address || ''}\\n🕒 Hours: ${hrs}`;
        }).join('\\n\\n');
        const header = isAskingOpen
          ? `Yes, our branches in this area are open! 🟢\\n\\n`
          : `Here are the matching branches! 📍\\n\\n`;
        fastOutput = `${header}${list}`;"""

new_direct = """        const list = directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        fastOutput = `Here are our branches matching *${userText.trim()}*! 📍\\n\\n${list}`;"""
js = js.replace(old_direct, new_direct)

# 4. Update session pending outlet query direct matches
old_pending = """    const list = matches.map(o => {
      const hrs = o.operating_hours || '10:00 AM - 10:00 PM Daily';
      return `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\\n${o.address || ''}\\n🕒 Hours: ${hrs}`;
    }).join('\\n\\n');
    const header = isAskingOpen
      ? `Yes! Here are the branch hours near *${userText.trim()}* (Open today): 🟢\\n\\n`
      : `Here are the matching branches near *${userText.trim()}*! 📍\\n\\n`;
    fastOutput = `${header}${list}`;"""

new_pending = """    const list = matches.map(o => formatOutletCard(o)).join('\\n\\n');
    fastOutput = `Here are our branches near *${userText.trim()}*! 📍\\n\\n${list}`;"""
js = js.replace(old_pending, new_pending)

# 5. Update prompt when user asks for outlets to provide quick tap options
old_prompt = """        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        const availableStates = Array.from(new Set(crmOutlets.map(o => o.state).filter(Boolean))).slice(0, 5).join(', ');
        fastOutput = `We have branches across *${availableStates}*! 📍\\n\\nWhich *City* or *State* are you looking for? (e.g. *Puchong*, *Subang*) — or tap 📎 ➡️ 📍 *Share Location* to find the nearest outlet instantly!`;"""

new_prompt = """        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        const availableStates = Array.from(new Set(crmOutlets.map(o => o.state).filter(Boolean))).slice(0, 5).join(', ');
        fastOutput = `We have branches across *${availableStates}*! 📍

Tap or reply any option below:
👉 Reply *Full list* — View all branch locations
👉 Reply with your *City* (e.g. *Puchong*, *Melaka*, *KL*)
👉 Tap 📎 ➔ 📍 *Share Location* to find the nearest open store!`;"""
js = js.replace(old_prompt, new_prompt)

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
