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

old_gps_prompt = """    if (isAskingNearbyWithoutGps) {
      delete sd.sessions[phone];
      fastOutput = "📍 To find the nearest branch to you, please share your location pin on WhatsApp (tap 📎 > Location > Send your current location), or reply with your city or area (e.g. *Puchong*, *KL*)!";
      isFastPath = true;"""

new_gps_button = """    if (isAskingNearbyWithoutGps) {
      delete sd.sessions[phone];
      const locPrompt = "📍 To find the nearest branch to you, please tap the button below to share your location, or reply with your city or area (e.g. *Puchong*, *KL*)!";
      isInteractiveMenu = true;
      interactiveMenuPayload = {
        messaging_product: 'whatsapp',
        recipient_type: 'individual',
        type: 'interactive',
        interactive: {
          type: 'location_request_message',
          body: {
            text: locPrompt
          },
          action: {
            name: 'send_location'
          }
        }
      };
      fastOutput = locPrompt;
      isFastPath = true;"""

if old_gps_prompt in clf_code:
    clf_code = clf_code.replace(old_gps_prompt, new_gps_button)
    print("Replaced text instructions with native location_request_message button!")
else:
    print("old_gps_prompt target string not found directly, checking...")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
