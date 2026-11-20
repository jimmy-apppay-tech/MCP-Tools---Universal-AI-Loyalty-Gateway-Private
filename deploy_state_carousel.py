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

clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# Find stateOutlets block
old_state_block = """  if (stateOutlets.length > 0) {
    const matchedStateName = stateOutlets[0].state || selectedState;
    const cards = stateOutlets.map(o => formatOutletCard(o)).join('\\n\\n');
    fastOutput = "📍 *" + matchedStateName + " Outlets* (" + stateOutlets.length + " " + (stateOutlets.length === 1 ? 'branch' : 'branches') + ")\\n\\n" + cards;
  } else {"""

new_state_block = """  if (stateOutlets.length >= 2) {
    const matchedStateName = stateOutlets[0].state || selectedState;
    const carouselPayload = buildOutletCarouselPayload(stateOutlets);
    if (carouselPayload) {
      isInteractiveMenu = true;
      interactiveMenuPayload = carouselPayload;
      fastOutput = `*${matchedStateName} Outlets* (${stateOutlets.length} branches). Swipe horizontally to explore:`;
    } else {
      const cards = stateOutlets.map(o => formatOutletCard(o)).join('\\n\\n');
      fastOutput = "*" + matchedStateName + " Outlets* (" + stateOutlets.length + " " + (stateOutlets.length === 1 ? 'branch' : 'branches') + ")\\n\\n" + cards;
    }
  } else if (stateOutlets.length === 1) {
    const single = stateOutlets[0];
    const cardPayload = buildSingleOutletCardPayload(single, `${single.state || selectedState} Outlet`);
    if (cardPayload) {
      isInteractiveMenu = true;
      interactiveMenuPayload = cardPayload;
      fastOutput = `*${single.outlet_name || 'Store'}*\\n${single.address || ''}\\n🕒 ${single.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
    } else {
      fastOutput = formatOutletCard(single);
    }
  } else {"""

if old_state_block in clf_code:
    clf_code = clf_code.replace(old_state_block, new_state_block)
    print("Replaced stateOutlets block with carousel and single card support!")
else:
    print("old_state_block not matched directly, checking...")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
