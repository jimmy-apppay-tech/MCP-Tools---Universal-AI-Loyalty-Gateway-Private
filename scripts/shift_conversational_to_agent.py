import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# Move Greetings to the AI Agent so it greets personally and dynamically
old_greeting = """  else if (isGreeting) {
    const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = isMember
      ? `${g}, ${memberName}! ✨ How can I help you today?`
      : `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today? Whether you're looking for our menu, branch locations, or today's specials, just let me know! 😊\\n\\n_(P.S. If you'd like to join our membership for a welcome treat, reply *Sign up* anytime! 🎁)_`;
    isFastPath = true;
  }"""

new_greeting = """  else if (isGreeting) {
    // Pass greetings to the AI Agent for a warm, dynamic, personalized greeting!
    isFastPath = false;
  }"""

js = js.replace(old_greeting, new_greeting)

# Also let Promo inquiries go to Agent if the user is asking open-ended questions like "any deals?"
# While leaving single-word "promo" on fast-path
old_promo_branch = "  // PROMOTIONS (Conversational intro + photo cards)\n  else if (isPromo) {"
new_promo_branch = """  // PROMOTIONS (Conversational intro + photo cards)
  else if (isPromo && words <= 2) {"""
js = js.replace(old_promo_branch, new_promo_branch)

old_camp_branch = "  // CAMPAIGNS (Conversational intro + photo cards)\n  else if (isCampaign) {"
new_camp_branch = """  // CAMPAIGNS (Conversational intro + photo cards)
  else if (isCampaign && words <= 2) {"""
js = js.replace(old_camp_branch, new_camp_branch)

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
