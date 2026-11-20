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

# 1. Update Parse Media & Message to support carousel interactive payload
pm_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Parse Media & Message')
pm_code = pm_node['parameters']['jsCode']

target_pm = "if (Array.isArray($json.interactiveItems) && $json.interactiveItems.length > 0) {"
replacement_pm = """// If interactive carousel payload was generated (e.g. for outlet horizontal swipe cards)
if ($json.isInteractiveMenu && $json.interactiveMenuPayload && $json.interactiveMenuPayload.interactive?.type === 'carousel') {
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

if (Array.isArray($json.interactiveItems) && $json.interactiveItems.length > 0) {"""

if target_pm in pm_code and "type === 'carousel'" not in pm_code:
    pm_node['parameters']['jsCode'] = pm_code.replace(target_pm, replacement_pm)
    print("Updated Parse Media & Message for carousel support.")

# 2. Update Unified Intent & Registration Classifier to build WhatsApp carousel for outlets
clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# Helper function to build carousel
carousel_helper = """
const DEFAULT_OUTLET_APP_ICON = "https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/assets/default_outlet.png";

const buildOutletCarouselPayload = (outletsList) => {
  if (!Array.isArray(outletsList) || outletsList.length < 2) return null;
  const cards = [];
  const displayOutlets = outletsList.slice(0, 10);
  
  for (let i = 0; i < displayOutlets.length; i++) {
    const o = displayOutlets[i];
    const cardTitle = String(o.outlet_name || 'Store').substring(0, 24);
    
    // Distance / neighbor indicator
    let bodyDesc = '';
    if (o.distanceFormatted) {
      bodyDesc += `📍 ${o.distanceFormatted} away\\n`;
    }
    const addr = String(o.address || [o.city, o.state].filter(Boolean).join(', ') || '').trim();
    if (addr) {
      bodyDesc += `${addr.substring(0, 60)}\\n`;
    }
    if (o.operating_hours) {
      bodyDesc += `🕒 ${String(o.operating_hours).substring(0, 30)}`;
    }
    bodyDesc = bodyDesc.trim() || 'Store details available upon request.';
    if (bodyDesc.length > 160) bodyDesc = bodyDesc.substring(0, 157) + '...';

    // Image URL: check branch custom photo, fallback to official app icon
    const headerImgUrl = (o.image_url || o.image?.src || DEFAULT_OUTLET_APP_ICON).trim();

    // Directions button (quick-reply with lat,lng)
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    const hasValidCoords = !isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999;
    const btnTitle = hasValidCoords ? 'Get Direction 📍' : 'View Info ℹ️';

    cards.push({
      card_index: i,
      header: {
        type: 'image',
        image: {
          link: headerImgUrl
        }
      },
      body: {
        text: `*${cardTitle}*\\n${bodyDesc}`
      },
      action: {
        buttons: [
          {
            type: 'reply',
            reply: {
              id: `outlet_dir_${o.outlet_id || i}`,
              title: btnTitle.substring(0, 20)
            }
          }
        ]
      }
    });
  }

  return {
    messaging_product: 'whatsapp',
    recipient_type: 'individual',
    type: 'interactive',
    interactive: {
      type: 'carousel',
      body: {
        text: '📍 *Here are the nearest branches found for you!* Swipe horizontally to explore:'
      },
      action: {
        cards: cards
      }
    }
  };
};
"""

# Inject carousel_helper before formatGroupedFullOutletList
if "buildOutletCarouselPayload" not in clf_code:
    target_idx = clf_code.find("const formatGroupedFullOutletList = () => {")
    if target_idx != -1:
        clf_code = clf_code[:target_idx] + carousel_helper + "\n" + clf_code[target_idx:]
        print("Injected buildOutletCarouselPayload helper into classifier.")

# Update isLiveLocation block to use carousel if >= 2 outlets found
live_loc_target = """      if (nearest.length > 0) {
        const top = nearest[0];
        const topBubble = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
        
        let otherBubbles = '';
        if (nearest.length > 1) {
          const others = nearest.slice(1).map(o => `• *${o.outlet_name}* (~${o.distanceFormatted}) — ${o.city || o.state || ''}`).join('\\n');
          otherBubbles = `[MSG_SPLIT]Other branches nearby:\\n${others}`;
        }
        fastOutput = `${topBubble}${otherBubbles}`;
      } else {"""

live_loc_replacement = """      if (nearest.length >= 2) {
        const carouselPayload = buildOutletCarouselPayload(nearest);
        if (carouselPayload) {
          isInteractiveMenu = true;
          interactiveMenuPayload = carouselPayload;
          fastOutput = `📍 Found ${nearest.length} branches near your location! Swipe through the cards below to view distances, hours, and get directions.`;
        } else {
          const top = nearest[0];
          const topBubble = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
          let otherBubbles = '';
          if (nearest.length > 1) {
            const others = nearest.slice(1).map(o => `• *${o.outlet_name}* (~${o.distanceFormatted}) — ${o.city || o.state || ''}`).join('\\n');
            otherBubbles = `[MSG_SPLIT]Other branches nearby:\\n${others}`;
          }
          fastOutput = `${topBubble}${otherBubbles}`;
        }
      } else if (nearest.length === 1) {
        const top = nearest[0];
        fastOutput = `📍 *Nearest Outlet Found!*\\n\\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\\n${top.address || top.city || ''}\\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
      } else {"""

if live_loc_target in clf_code:
    clf_code = clf_code.replace(live_loc_target, live_loc_replacement)
    print("Updated isLiveLocation with carousel support.")

# Update area search block to also use carousel if >= 2 outlets found
area_target = """        let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
        message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        
        if (outletResult.neighborMatches.length > 0) {
          message += `\\n\\n📍 *Other Nearby Branches (within 10km):*\\n`;
          message += outletResult.neighborMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        }
        fastOutput = message;"""

area_replacement = """        if (allOutlets.length >= 2) {
          const carouselPayload = buildOutletCarouselPayload(allOutlets);
          if (carouselPayload) {
            isInteractiveMenu = true;
            interactiveMenuPayload = carouselPayload;
            fastOutput = `📍 Here are our branches ${headerLocation}! Swipe horizontally to view branch details and get directions.`;
          } else {
            let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
            message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
            if (outletResult.neighborMatches.length > 0) {
              message += `\\n\\n📍 *Other Nearby Branches (within 10km):*\\n`;
              message += outletResult.neighborMatches.map(o => formatOutletCard(o)).join('\\n\\n');
            }
            fastOutput = message;
          }
        } else {
          let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
          message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
          fastOutput = message;
        }"""

if area_target in clf_code:
    clf_code = clf_code.replace(area_target, area_replacement)
    print("Updated area search with carousel support.")

# Also handle direction button click: "outlet_dir_X"
dir_click_handler = """
  // OUTLET DIRECTION BUTTON CLICK
  if (norm.startsWith('outlet_dir_') || /^outlet_dir_\\d+$/i.test(norm)) {
    const outletId = norm.replace('outlet_dir_', '').trim();
    const matchedOutlet = crmOutlets.find(o => String(o.outlet_id) === outletId || String(o.id) === outletId);
    if (matchedOutlet) {
      const lat = parseFloat(matchedOutlet.latitude);
      const lon = parseFloat(matchedOutlet.longitude);
      const mapUrl = (!isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999)
        ? `https://maps.google.com/?q=${lat},${lon}`
        : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent((matchedOutlet.outlet_name || matchedOutlet.name || 'Store') + ' ' + (matchedOutlet.city || ''))}`;
      fastOutput = `📍 *Directions to ${matchedOutlet.outlet_name || matchedOutlet.name}*\\n\\n${matchedOutlet.address || matchedOutlet.city || ''}\\n\\n👉 Tap link to open Google Maps:\\n${mapUrl}`;
      isFastPath = true;
    }
  }
"""

if "outlet_dir_" not in clf_code:
    idx_menu_click = clf_code.find("// SUPPORT TICKET / FEEDBACK BUTTON CLICKS")
    if idx_menu_click != -1:
        clf_code = clf_code[:idx_menu_click] + dir_click_handler + "\n" + clf_code[idx_menu_click:]
        print("Injected outlet_dir_ click handler.")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
