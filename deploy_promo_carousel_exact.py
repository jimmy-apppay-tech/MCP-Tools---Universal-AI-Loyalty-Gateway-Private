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

# Find exact start and end of isPromo || isCampaign
idx = clf_code.find("else if (isPromo || isCampaign) {")
idx_end = clf_code.find("fastOutput = bubbles.join('[MSG_SPLIT]');\n      isFastPath = true;\n    }", idx)
idx_end += len("fastOutput = bubbles.join('[MSG_SPLIT]');\n      isFastPath = true;\n    }")

replacement_promo = """else if (isPromo || isCampaign) {
    const isMenuButton = interactiveId === 'menu_promos' || interactiveId === 'menu_campaigns' || interactiveId === 'more_campaigns' || norm === 'promo' || norm === 'campaign';
    const items = isCampaign ? crmCampaigns : (crmPromos.length > 0 ? crmPromos : crmCampaigns);

    if (items.length >= 2) {
      const carouselPayload = buildCampaignCarouselPayload(items, isCampaign);
      if (carouselPayload) {
        isInteractiveMenu = true;
        interactiveMenuPayload = carouselPayload;
        fastOutput = isCampaign ? `🎉 Ongoing Campaigns at *${brandName}*. Swipe horizontally to explore:` : `✨ Latest Promotions at *${brandName}*. Swipe horizontally to explore:`;
        isFastPath = true;
      } else {
        const bubbles = [isCampaign ? `🎉 *Ongoing Campaigns at ${brandName}:*` : `✨ *Latest Promotions at ${brandName}:*`];
        items.slice(0, 3).forEach(item => {
          const imgTag = item.image_url ? `[MEDIA_IMAGE: ${item.image_url}]\\n` : '';
          bubbles.push(`${imgTag}*${item.title}*`);
        });
        fastOutput = bubbles.join('[MSG_SPLIT]');
        isFastPath = true;
      }
    } else if (items.length === 1) {
      const single = items[0];
      const cardPayload = buildSingleCampaignCardPayload(single, isCampaign);
      if (cardPayload) {
        isInteractiveMenu = true;
        interactiveMenuPayload = cardPayload;
        fastOutput = `*${single.title || single.name || 'Special Offer'}*`;
        isFastPath = true;
      } else {
        fastOutput = `*${single.title || single.name || 'Special Offer'}*`;
        isFastPath = true;
      }
    }"""

if idx != -1 and idx_end != -1:
    clf_code = clf_code[:idx] + replacement_promo + clf_code[idx_end:]
    print("Replaced isPromo || isCampaign with interactive carousel successfully!")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
