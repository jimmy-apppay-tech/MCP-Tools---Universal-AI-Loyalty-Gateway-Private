with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Dynamic lively stamp messages based on completion progress
old_stamp_handler = """  // STAMPS
  else if (isStamp) {
    if (isMember) {
      const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
      mediaUrl = sUrl;
      hasMedia = true;
      fastOutput = '[MEDIA_IMAGE: ' + sUrl + ']\\n' + (checkCRM.brand_name || 'Oasis') + ' Stamp Card';
    } else {
      fastOutput = 'Digital stamps are exclusive to members! Reply *Sign up* to start collecting stamps. 🎯';
    }
    isFastPath = true;
  }"""

new_stamp_handler = """  // STAMPS
  else if (isStamp) {
    if (isMember) {
      const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
      mediaUrl = sUrl;
      hasMedia = true;
      
      const stCount = Number(checkCRM.stamps ?? 0);
      const stTarget = Number(checkCRM.stamps_target ?? 10);
      const remaining = Math.max(0, stTarget - stCount);
      let cheerMsg = 'Collect stamps on every visit to unlock exclusive rewards! 🎯';

      if (stCount >= stTarget) {
        cheerMsg = `🎉 *Woohoo, you did it!* You have collected all ${stCount}/${stTarget} stamps! Visit counter to claim your special reward! 🎁✨`;
      } else if (remaining === 1) {
        cheerMsg = `🔥 *Almost there!* Just *1 more stamp* to unlock your special reward! You can do this! 🚀`;
      } else if (remaining <= 3) {
        cheerMsg = `⚡ *So close!* You have ${stCount}/${stTarget} stamps — only *${remaining} more* to go! Keep it up! ✨`;
      } else if (stCount >= Math.floor(stTarget / 2)) {
        cheerMsg = `🌟 *Yay, more than halfway there!* You\\'ve collected ${stCount}/${stTarget} stamps! 🎯`;
      } else if (stCount > 0) {
        cheerMsg = `Great start, ${memberName}! You have collected ${stCount}/${stTarget} stamps. Collect ${remaining} more for a reward! 🎟️`;
      }

      fastOutput = `[MEDIA_IMAGE: ${sUrl}]\\n${cheerMsg}`;
    } else {
      fastOutput = 'Digital stamps are exclusive to members! Reply *Sign up* to start collecting stamps. 🎯';
    }
    isFastPath = true;
  }"""

assert old_stamp_handler in text, "old_stamp_handler not found!"
text = text.replace(old_stamp_handler, new_stamp_handler, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated clf_code_current.js with lively stamp progress messages!")

# Deploy to n8n
import requests, re
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    t = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', t)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for node in wf.get('nodes', []):
    if node.get('name') == 'Unified Intent & Registration Classifier':
        node['parameters']['jsCode'] = text
        print('Injected updated classifier code into workflow node')
        break

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Save status:', res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print('Activate status:', act.status_code)
