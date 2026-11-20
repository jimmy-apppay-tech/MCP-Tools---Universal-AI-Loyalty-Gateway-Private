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

# 1. Update Parse Media & Message to route carousel properly
pm_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Parse Media & Message')
pm_code = pm_node['parameters']['jsCode']

# Let's inspect Parse Media & Message
if "interactive?.type === 'carousel'" not in pm_code:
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
    pm_node['parameters']['jsCode'] = pm_code.replace(target_pm, replacement_pm)
    print("Added carousel handler to Parse Media & Message.")

# 2. Update Unified Intent & Registration Classifier
clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# Ensure DEFAULT_OUTLET_APP_ICON uses DigitalOcean public image directly
old_helper_target = 'const DEFAULT_OUTLET_APP_ICON = "https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/assets/default_outlet.png";'
new_helper_target = 'const DEFAULT_OUTLET_APP_ICON = "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/fb58eb385a7bdf1b79caf6cabb08ef3353989415.png";'

if old_helper_target in clf_code:
    clf_code = clf_code.replace(old_helper_target, new_helper_target)
    print("Replaced DEFAULT_OUTLET_APP_ICON with public CDN image.")

# Locate exact area search block
area_search_code = """        let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
        message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');

        if (outletResult.neighborMatches && outletResult.neighborMatches.length > 0) {
          message += `\\n\\n📍 *Other Nearby Branches (within 10km):*\\n\\n`;
          message += outletResult.neighborMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        }

        fastOutput = message;
        isFastPath = true;"""

area_carousel_code = """        if (allOutlets.length >= 2) {
          const carouselPayload = buildOutletCarouselPayload(allOutlets);
          if (carouselPayload) {
            isInteractiveMenu = true;
            interactiveMenuPayload = carouselPayload;
            fastOutput = `📍 Here are our branches ${headerLocation}! Swipe horizontally through the cards to view branch details and get directions.`;
            isFastPath = true;
          } else {
            let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
            message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
            if (outletResult.neighborMatches && outletResult.neighborMatches.length > 0) {
              message += `\\n\\n📍 *Other Nearby Branches (within 10km):*\\n\\n`;
              message += outletResult.neighborMatches.map(o => formatOutletCard(o)).join('\\n\\n');
            }
            fastOutput = message;
            isFastPath = true;
          }
        } else {
          let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
          message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
          fastOutput = message;
          isFastPath = true;
        }"""

print('Is area_search_code found?', area_search_code in clf_code)
if area_search_code in clf_code:
    clf_code = clf_code.replace(area_search_code, area_carousel_code)
    print("Replaced area search with carousel logic.")
else:
    # Try finding by substring
    sub_target = "message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');"
    print('Is sub_target in clf_code?', sub_target in clf_code)

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
