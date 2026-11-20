with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Add userLocation extraction at top
old_top = "const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};\nconst userText = String(ext.userText || '').trim();"
new_top = """const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const userText = String(ext.userText || '').trim();
const userLocation = ext.userLocation || null;"""

assert old_top in text, "old_top not found!"
text = text.replace(old_top, new_top, 1)

# 2. Add Haversine distance calculator & findNearestOutlets helper
haversine_helper = """// Haversine Geolocation Distance Calculation (km)
const calculateDistanceKm = (lat1, lon1, lat2, lon2) => {
  const R = 6371; // Earth radius in km
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
};

const findNearestOutlets = (userLat, userLon, limit = 3) => {
  const valid = [];
  for (const o of crmOutlets) {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999) {
      const dist = calculateDistanceKm(userLat, userLon, lat, lon);
      valid.push({
        ...o,
        distanceKm: dist,
        distanceFormatted: dist < 1 ? `${Math.round(dist * 1000)} m` : `${dist.toFixed(1)} km`
      });
    }
  }
  valid.sort((a, b) => a.distanceKm - b.distanceKm);
  return valid.slice(0, limit);
};
"""

target_loc = "const findMatchingOutlets = (queryText) => {"
assert target_loc in text, "findMatchingOutlets not found!"
text = text.replace(target_loc, haversine_helper + "\n" + target_loc, 1)

# 3. Add location detection to intent definitions & handler
old_is_outlet = "const isOutlet = hasWord("
new_is_outlet = "const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);\nconst isOutlet = isLiveLocation || hasWord("

assert old_is_outlet in text, "old_is_outlet not found!"
text = text.replace(old_is_outlet, new_is_outlet, 1)

# In anyIntent:
old_any_intent = "const anyIntent = (isGreeting || isBalance || isHistory || isVoucher || isUseNow || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);"
new_any_intent = "const anyIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);"

assert old_any_intent in text, "old_any_intent not found!"
text = text.replace(old_any_intent, new_any_intent, 1)

# 4. Handle isLiveLocation in OUTLETS block
old_outlet_block = """  // OUTLETS
  else if (isOutlet) {
    if (isAllListRequest) {
      fastOutput = formatGroupedFullOutletList();
      isFastPath = true;
    } else {
      const directMatches = findMatchingOutlets(userText);
      if (directMatches.length > 0) {
        const list = directMatches.map(o => `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\n🏠 ${o.address || ''}`).join('\n\n');
        fastOutput = `Here are the matching branches! 📍\n\n${list}`;
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        fastOutput = `Which *State* or *City* are you looking for? (e.g. Selangor, Puchong) — or reply *full list* to see all branches! 📍`;
        isFastPath = true;
      }
    }
  }"""

new_outlet_block = """  // OUTLETS & LIVE GPS LOCATION
  else if (isOutlet) {
    if (isLiveLocation) {
      delete sd.sessions[phone];
      const nearest = findNearestOutlets(userLocation.latitude, userLocation.longitude, 3);
      if (nearest.length > 0) {
        const top = nearest[0];
        const topBubble = `📍 *Nearest Branch Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n🏠 ${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}\\n\\n🗺️ [Open Directions in Google Maps](${top.google_maps_url || `https://maps.google.com/?q=${top.latitude},${top.longitude}`})`;
        
        let otherBubbles = '';
        if (nearest.length > 1) {
          const others = nearest.slice(1).map(o => `• *${o.outlet_name}* (~${o.distanceFormatted}) — ${o.city || o.state || ''}`).join('\\n');
          otherBubbles = `[MSG_SPLIT]Other branches nearby:\\n${others}`;
        }
        fastOutput = `${topBubble}${otherBubbles}`;
      } else {
        fastOutput = `We couldn't calculate the distance to our branches from your location. Reply with your city or state (e.g. *Puchong*) or *full list* to view all branches! 📍`;
      }
      isFastPath = true;
    } else if (isAllListRequest) {
      fastOutput = formatGroupedFullOutletList();
      isFastPath = true;
    } else {
      const directMatches = findMatchingOutlets(userText);
      if (directMatches.length > 0) {
        const list = directMatches.map(o => `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\n🏠 ${o.address || ''}`).join('\n\n');
        fastOutput = `Here are the matching branches! 📍\n\n${list}`;
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        fastOutput = `Which *State* or *City* are you looking for? (e.g. Selangor, Puchong) — or share your 📍 *Location* to find the nearest outlet!`;
        isFastPath = true;
      }
    }
  }"""

assert old_outlet_block in text, "old_outlet_block not found!"
text = text.replace(old_outlet_block, new_outlet_block, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated clf_code_current.js with Live GPS Location Haversine nearest outlet support!")

# Deploy to n8n
import requests, re
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    t = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', t)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for node in wf.get('nodes', []):
    if node.get('name') == 'Unified Intent & Registration Classifier':
        node['parameters']['jsCode'] = text
        print('Injected updated classifier code into workflow node')
        break

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Save status:', res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print('Activate status:', act.status_code)
