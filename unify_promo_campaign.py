import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        code = n['parameters']['jsCode']
        break

idx_promo = code.find('// PROMOTIONS (Conversational intro + photo cards)')
idx_balance = code.find('// POINTS & WALLET BALANCE', idx_promo)

# Replace both PROMOTIONS and CAMPAIGNS blocks with clean unified routing:
# 1. Button tap (menu_promos, menu_campaigns, more_campaigns) -> Quick FastPath cards
# 2. Conversational questions ("any campaign now?", "any promo now?", etc.) -> Pass to AI Agent for natural response with photos
new_promo_campaign = '''// PROMOTIONS & CAMPAIGNS (Unified Hybrid Routing)
  else if (isPromo || isCampaign) {
    const isMenuButton = interactiveId === 'menu_promos' || interactiveId === 'menu_campaigns' || interactiveId === 'more_campaigns' || norm === 'promo' || norm === 'campaign';

    if (isMenuButton) {
      const items = isCampaign ? crmCampaigns : (crmPromos.length > 0 ? crmPromos : crmCampaigns);
      if (items.length > 0) {
        const topItems = items.slice(0, 3);
        const introMsg = isCampaign 
          ? `🎉 *Ongoing Campaigns at ${brandName}:*` 
          : `✨ *Latest Promotions at ${brandName}:*`;
        const bubbles = [introMsg];

        topItems.forEach(item => {
          const imgTag = item.image_url ? `[MEDIA_IMAGE: ${item.image_url}]\\n` : '';
          const sub = item.subtitle && item.subtitle !== '-' && item.subtitle !== item.title ? `\\n${item.subtitle}` : '';
          const trig = (item.trigger_value && parseFloat(item.trigger_value) > 0) ? `\\nMin Spend: RM ${parseFloat(item.trigger_value).toFixed(2)}` : '';
          bubbles.push(`${imgTag}*${item.title}*${sub}${trig}`);
        });

        fastOutput = bubbles.join('[MSG_SPLIT]');
        isFastPath = true;
      } else {
        fastOutput = `There are no active ${isCampaign ? 'campaigns' : 'promotions'} at the moment. Stay tuned for exciting updates! 😊`;
        isFastPath = true;
      }
    } else {
      // Natural conversational question (e.g. "any campaign now?", "any promo now?", "got discount today ah?")
      // Bypass FastPath so the AI Agent replies naturally with photos and details!
    }
  }

  '''

code = code[:idx_promo] + new_promo_campaign + code[idx_balance:]

for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        n['parameters']['jsCode'] = code

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put(url, headers=headers, json=payload)
print('Unified promo and campaign routing in classifier, status:', res.status_code)
