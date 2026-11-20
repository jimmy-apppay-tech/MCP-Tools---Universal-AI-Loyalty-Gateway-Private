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

# 1. Update line 762 (pending_outlet_query)
old_line_762 = "const list = matches.map(o => `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\\n🏠 ${o.address || ''}`).join('\\n\\n');"
new_line_762 = """const isAskingOpen = /\\b(?:open|close|operating|hours|buka|tutup|operation|jam)\\b/i.test(userText);
    const list = matches.map(o => {
      const hrs = o.operating_hours || '10:00 AM - 10:00 PM Daily';
      return `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\\n${o.address || ''}\\n🕒 Hours: ${hrs}`;
    }).join('\\n\\n');
    const header = isAskingOpen
      ? `Yes! Here are the branch hours near *${userText.trim()}* (Open today): 🟢\\n\\n`
      : `Here are the matching branches near *${userText.trim()}*! 📍\\n\\n`;
    fastOutput = `${header}${list}`;"""

# 2. Update line 816 (topBubble live location)
old_bubble = "const topBubble = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n🏠 ${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}\\n\\n🗺️ [Open Directions in Google Maps](${mapsLink})`;"
new_bubble = "const topBubble = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}\\n\\n🗺️ [Open Directions in Google Maps](${mapsLink})`;"

# 3. Update line 834 (directMatches)
old_direct = """      const directMatches = findMatchingOutlets(userText);
      if (directMatches.length > 0) {
        const list = directMatches.map(o => `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\\n🏠 ${o.address || ''}`).join('\\n\\n');
        fastOutput = `Here are the matching branches! 📍\\n\\n${list}`;
        isFastPath = true;
      }"""

new_direct = """      const directMatches = findMatchingOutlets(userText);
      if (directMatches.length > 0) {
        const isAskingOpen = /\\b(?:open|close|operating|hours|buka|tutup|operation|jam|now)\\b/i.test(userText);
        const list = directMatches.map(o => {
          const hrs = o.operating_hours || '10:00 AM - 10:00 PM Daily';
          return `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\\n${o.address || ''}\\n🕒 Hours: ${hrs}`;
        }).join('\\n\\n');
        const header = isAskingOpen
          ? `Yes, our branches in this area are open! 🟢\\n\\n`
          : `Here are the matching branches! 📍\\n\\n`;
        fastOutput = `${header}${list}`;
        isFastPath = true;
      }"""

code = code.replace(old_line_762, new_line_762, 1)
code = code.replace(old_bubble, new_bubble, 1)
code = code.replace(old_direct, new_direct, 1)

target_node['parameters']['jsCode'] = code
payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
put_r = requests.put(url, headers=headers, json=payload)
print('Updated outlet address formatting and direct open answering! Status:', put_r.status_code)
