import re
import requests

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

# 1. Update Parse Media & Message to support single cta_url cards
pm_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Parse Media & Message')
pm_code = pm_node['parameters']['jsCode']

# Let's ensure single interactive cta_url also passes through
if "interactive?.type === 'cta_url'" not in pm_code:
    target_pm = "if ($json.isInteractiveMenu && $json.interactiveMenuPayload && $json.interactiveMenuPayload.interactive?.type === 'carousel') {"
    replacement_pm = """// If interactive carousel or single cta_url card was generated
if ($json.isInteractiveMenu && $json.interactiveMenuPayload && ($json.interactiveMenuPayload.interactive?.type === 'carousel' || $json.interactiveMenuPayload.interactive?.type === 'cta_url')) {
  items.push({
    has_media: false,
    media_url: null,
    is_interactive_menu: true,
    interactive_payload: $json.interactiveMenuPayload,
    caption: $json.fastOutput || '',
    text: $json.fastOutput || '',
    output: $json.fastOutput || ''
  });
  return items;
}

if ($json.isInteractiveMenu && $json.interactiveMenuPayload && $json.interactiveMenuPayload.interactive?.type === 'carousel') {"""
    pm_node['parameters']['jsCode'] = pm_code.replace(target_pm, replacement_pm)
    print("Updated Parse Media & Message to support cta_url single card.")

# 2. Update Unified Intent & Registration Classifier
clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# Helper function to build single outlet card
single_card_helper = """
const buildSingleOutletCardPayload = (o, headerPrefix = 'Nearest Outlet Found! 📍') => {
  const cardTitle = String(o.outlet_name || 'Store').substring(0, 24);
  let bodyDesc = '';
  if (o.distanceFormatted) {
    bodyDesc += `📍 ~*${o.distanceFormatted}* away\\n`;
  }
  const addr = String(o.address || [o.city, o.state].filter(Boolean).join(', ') || '').trim();
  if (addr) {
    bodyDesc += `${addr}\\n`;
  }
  if (o.operating_hours) {
    bodyDesc += `🕒 ${String(o.operating_hours)}`;
  }
  bodyDesc = bodyDesc.trim() || 'Store details available upon request.';

  const headerImgUrl = (o.image_url || o.image?.src || DEFAULT_OUTLET_APP_ICON).trim();

  const lat = parseFloat(o.latitude);
  const lon = parseFloat(o.longitude);
  const hasValidCoords = !isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999;
  const mapUrl = hasValidCoords
    ? `https://maps.google.com/?q=${lat},${lon}`
    : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent((o.outlet_name || 'Store') + ' ' + (o.city || ''))}`;

  return {
    messaging_product: 'whatsapp',
    recipient_type: 'individual',
    type: 'interactive',
    interactive: {
      type: 'cta_url',
      header: {
        type: 'image',
        image: {
          link: headerImgUrl
        }
      },
      body: {
        text: `📍 *${headerPrefix}*\\n\\n🏪 *${cardTitle}*\\n${bodyDesc}`
      },
      action: {
        name: 'cta_url',
        parameters: {
          display_text: 'Get Directions 📍',
          url: mapUrl
        }
      }
    }
  };
};
"""

if "buildSingleOutletCardPayload" not in clf_code:
    idx_target = clf_code.find("const formatGroupedFullOutletList = () => {")
    clf_code = clf_code[:idx_target] + single_card_helper + "\n" + clf_code[idx_target:]
    print("Injected buildSingleOutletCardPayload helper.")

# 3. Update cascading radius in findNearestOutlets:
# If a radius has < 3 outlets, let it cascade outward so we get 3-5 outlets for a rich carousel!
cascading_target = """    const inRadius = valid.filter(o => o.distanceKm <= r);
    if (inRadius.length > 0) {
      return { outlets: inRadius.slice(0, maxLimit), radiusTier: r };
    }"""

cascading_replacement = """    const inRadius = valid.filter(o => o.distanceKm <= r);
    if (inRadius.length >= minLimit || r === 10) {
      if (inRadius.length > 0) {
        return { outlets: inRadius.slice(0, maxLimit), radiusTier: r };
      }
    }"""

if cascading_target in clf_code:
    clf_code = clf_code.replace(cascading_target, cascading_replacement)
    print("Updated findNearestOutlets to ensure >= 3 outlets cascade for carousel.")

# 4. Update isLiveLocation single card fallback
single_fallback_target = """      } else if (nearest.length === 1) {
        const top = nearest[0];
        fastOutput = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;"""

single_fallback_replacement = """      } else if (nearest.length === 1) {
        const top = nearest[0];
        const cardPayload = buildSingleOutletCardPayload(top, 'Nearest Outlet Found! 📍');
        if (cardPayload) {
          isInteractiveMenu = true;
          interactiveMenuPayload = cardPayload;
          fastOutput = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
        } else {
          fastOutput = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
        }"""

if single_fallback_target in clf_code:
    clf_code = clf_code.replace(single_fallback_target, single_fallback_replacement)
    print("Updated isLiveLocation single card with buildSingleOutletCardPayload.")

# 5. Update area search single card fallback
area_single_target = """        } else {
          let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
          message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
          fastOutput = message;
        }"""

area_single_replacement = """        } else {
          const single = (outletResult.directMatches && outletResult.directMatches.length > 0) ? outletResult.directMatches[0] : allOutlets[0];
          const cardPayload = buildSingleOutletCardPayload(single, `Branch in ${matchedLocationName || 'Area'} 📍`);
          if (cardPayload) {
            isInteractiveMenu = true;
            interactiveMenuPayload = cardPayload;
            fastOutput = `📍 *${single.outlet_name || 'Store'}*\\n${single.address || ''}\\n🕒 ${single.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
          } else {
            let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
            message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
            fastOutput = message;
          }
        }"""

if area_single_target in clf_code:
    clf_code = clf_code.replace(area_single_target, area_single_replacement)
    print("Updated area search single card with buildSingleOutletCardPayload.")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
