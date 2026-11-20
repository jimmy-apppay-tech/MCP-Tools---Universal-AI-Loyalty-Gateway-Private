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

# 1. Update buildOutletCarouselPayload in Unified Intent & Registration Classifier
clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# Replace buildOutletCarouselPayload with Meta-compliant cta_url structure
old_fn_start = "const buildOutletCarouselPayload = (outletsList) => {"
idx_start = clf_code.find(old_fn_start)
idx_end = clf_code.find("const formatGroupedFullOutletList = () => {")

new_carousel_fn = """const buildOutletCarouselPayload = (outletsList) => {
  if (!Array.isArray(outletsList) || outletsList.length < 2) return null;
  const cards = [];
  const displayOutlets = outletsList.slice(0, 10);
  
  for (let i = 0; i < displayOutlets.length; i++) {
    const o = displayOutlets[i];
    const cardTitle = String(o.outlet_name || 'Store').substring(0, 24);
    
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

    // Directions URL: Google Maps link
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    const hasValidCoords = !isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999;
    const mapUrl = hasValidCoords
      ? `https://maps.google.com/?q=${lat},${lon}`
      : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent((o.outlet_name || 'Store') + ' ' + (o.city || ''))}`;

    // Meta WhatsApp Cloud API Carousel Card Structure with cta_url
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
        name: 'cta_url',
        parameters: {
          display_text: 'Get Directions 📍',
          url: mapUrl
        }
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
        text: '📍 *Here are the branches found for you!* Swipe horizontally to explore:'
      },
      action: {
        cards: cards
      }
    }
  };
};
"""

if idx_start != -1 and idx_end != -1:
    clf_code = clf_code[:idx_start] + new_carousel_fn + "\n" + clf_code[idx_end:]
    print("Replaced buildOutletCarouselPayload with Meta Cloud API cta_url structure.")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
