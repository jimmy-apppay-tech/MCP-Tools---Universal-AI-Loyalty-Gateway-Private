import requests
import re

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

clf_node = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
js = clf_node['parameters']['jsCode']

# Target campaign block
old_campaign_block = r'''  // CAMPAIGNS \(Max 3 separate bubbles, clean formatting, less emoji\)
  else if \(isCampaign\) \{
    const camps = crmCampaigns;
    if \(camps\.length > 0\) \{
      const topCamps = camps\.slice\(0, 3\);
      const bubbles = topCamps\.map\(c => \{
        const imgTag = c\.image_url \? `\[MEDIA_IMAGE: \$\{c\.image_url\}\]\\n` : '';
        const trig = \(c\.trigger_value && parseFloat\(c\.trigger_value\) > 0\) \? `\\nMin Spend: RM \$\{parseFloat\(c\.trigger_value\)\.toFixed\(2\)\}` : '';
        return `\$\{imgTag\}\*\$\{c\.title\}\*\$\{trig\}`;
      \}\);
      fastOutput = bubbles\.join\('\[MSG_SPLIT\]'\);
      isFastPath = true;
    \} else \{
      fastOutput = `There are no active campaigns at the moment\.`;
      isFastPath = true;
    \}
  \}'''

new_campaign_block = '''  // CAMPAIGNS (Conversational intro + photo cards)
  else if (isCampaign) {
    const camps = crmCampaigns;
    if (camps.length > 0) {
      const topCamps = camps.slice(0, 3);
      const introMsg = `Yes! Here are our ongoing campaigns right now at *${brandName}*: 🎉`;
      const bubbles = [introMsg];
      
      topCamps.forEach(c => {
        const imgTag = c.image_url ? `[MEDIA_IMAGE: ${c.image_url}]\n` : '';
        const trig = (c.trigger_value && parseFloat(c.trigger_value) > 0) ? `\nMin Spend: RM ${parseFloat(c.trigger_value).toFixed(2)}` : '';
        bubbles.push(`${imgTag}*${c.title}*${trig}`);
      });
      
      fastOutput = bubbles.join('[MSG_SPLIT]');
      isFastPath = true;
    } else {
      fastOutput = `There are no active campaigns at the moment. Stay tuned for exciting updates! 😊`;
      isFastPath = true;
    }
  }'''

# Also update PROMOS to have the same natural intro!
old_promo_block = r'''  // PROMOTIONS \(Max 3 separate bubbles, clean formatting, less emoji\)
  else if \(isPromo\) \{
    const promos = crmPromos;
    if \(promos\.length > 0\) \{
      // Pick up to 3 promotions
      const topPromos = promos\.slice\(0, 3\);
      const bubbles = topPromos\.map\(p => \{
        const imgTag = p\.image_url \? `\[MEDIA_IMAGE: \$\{p\.image_url\}\]\\n` : '';
        const sub = p\.subtitle && p\.subtitle !== '-' && p\.subtitle !== p\.title \? `\\n\$\{p\.subtitle\}` : '';
        return `\$\{imgTag\}\*\$\{p\.title\}\*\$\{sub\}`;
      \}\);
      fastOutput = bubbles\.join\('\[MSG_SPLIT\]'\);
      isFastPath = true;
    \} else \{
      fastOutput = `There are no active promotions at the moment\.`;
      isFastPath = true;
    \}
  \}'''

new_promo_block = '''  // PROMOTIONS (Conversational intro + photo cards)
  else if (isPromo) {
    const promos = crmPromos;
    if (promos.length > 0) {
      const topPromos = promos.slice(0, 3);
      const introMsg = `Yes! Here are our latest promotions right now at *${brandName}*: ✨`;
      const bubbles = [introMsg];
      
      topPromos.forEach(p => {
        const imgTag = p.image_url ? `[MEDIA_IMAGE: ${p.image_url}]\n` : '';
        const sub = p.subtitle && p.subtitle !== '-' && p.subtitle !== p.title ? `\n${p.subtitle}` : '';
        bubbles.push(`${imgTag}*${p.title}*${sub}`);
      });
      
      fastOutput = bubbles.join('[MSG_SPLIT]');
      isFastPath = true;
    } else {
      fastOutput = `There are no active promotions at the moment. Stay tuned for exciting updates! 😊`;
      isFastPath = true;
    }
  }'''

if re.search(old_campaign_block, js):
    js = re.sub(old_campaign_block, new_campaign_block, js, count=1)
    print("Replaced Campaign block!")
else:
    print("Warning: old_campaign_block not matched")

if re.search(old_promo_block, js):
    js = re.sub(old_promo_block, new_promo_block, js, count=1)
    print("Replaced Promo block!")
else:
    print("Warning: old_promo_block not matched")

clf_node['parameters']['jsCode'] = js

# Save back to n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Updated n8n status:", res_put.status_code)
