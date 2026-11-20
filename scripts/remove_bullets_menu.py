import requests
import json
import re

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
js = clf['parameters']['jsCode']

# Clean menu block without bullet dots •
clean_menu_block = r'''  else if (isHelp) {
    if (isMember) {
      fastOutput = `✨ *${brandName} Member Menu* ✨
Hi ${memberName}! Here is everything I can do for you. Just type any shortcut keyword below:

💳 *Member & Pass*
*QR* or *Card* — Show your digital counter scan pass
*Points* or *Balance* — Check live points & wallet balance
*History* — View recent spending & top-up transactions
*Profile* or *Edit profile* — View & update your profile

🎟️ *Rewards & Perks*
*Vouchers* — View your active voucher cards
*Use now* — Enter PIN & generate counter redemption pass
*Stamp* — Track your digital stamp card progress

🛍️ *Discovery & Support*
*Promos* — Explore today's special deals & offers
*Campaigns* — View ongoing brand events & lucky draws
*Outlets* — Find nearby store locations & opening hours
*Feedback* — Submit feedback or contact customer care
*RESET* — Start a fresh conversation session

What would you like to check today? 😊`;
    } else {
      fastOutput = `✨ *Welcome to ${brandName}!* ✨
Here is what you can do. Just type any keyword below:

*Sign up* — Register in 1 minute to earn points & free treats 🎁
*Promos* — Browse today's special promotions & discounts 🔥
*Campaigns* — Discover our active events & lucky draws 🎉
*Outlets* — Find store locations, addresses & opening hours 📍
*Feedback* — Share your feedback with our Customer Care 💬
*RESET* — Start a fresh chat session 🔄

Reply *Sign up* to become a member and claim your welcome bonus! 😊`;
    }
    isFastPath = true;
  }'''

old_help_pattern = r'  else if \(isHelp\) \{[\s\S]*?isFastPath = true;\s*\}'

if re.search(old_help_pattern, js):
    js = re.sub(old_help_pattern, clean_menu_block, js, count=1)
    print("Removed bullet dots from Menu in Classifier!")
else:
    print("Warning: old_help_pattern not matched")

clf['parameters']['jsCode'] = js

# Save back to n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Updated n8n status:", res_put.status_code)
