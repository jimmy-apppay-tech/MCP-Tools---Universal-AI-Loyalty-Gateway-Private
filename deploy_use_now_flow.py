with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Add isUseNow
old_intent_def = """const isVoucher = ok && !isStamp && !isQR && (
  norm === 'voucher' || norm === 'vouchers' || norm === 'kupon' || norm === 'baucar' || norm === 'coupon' || norm === 'coupons'
);"""

new_intent_def = """const isUseNow = ok && !isStamp && (
  norm === 'use now' || norm === 'use' || norm === 'redeem' || norm === 'guna' || norm === 'tebus' ||
  hasWord('use now', 'redeem voucher', 'tebus baucar', 'guna baucar')
);
const isVoucher = ok && !isStamp && !isQR && !isUseNow && (
  norm === 'voucher' || norm === 'vouchers' || norm === 'kupon' || norm === 'baucar' || norm === 'coupon' || norm === 'coupons'
);"""

assert old_intent_def in text, "old_intent_def not found!"
text = text.replace(old_intent_def, new_intent_def, 1)

# 2. Update anyIntent
old_any_intent = "const anyIntent = (isGreeting || isBalance || isHistory || isVoucher || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);"
new_any_intent = "const anyIntent = (isGreeting || isBalance || isHistory || isVoucher || isUseNow || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);"

assert old_any_intent in text, "old_any_intent not found!"
text = text.replace(old_any_intent, new_any_intent, 1)

# 3. Update VOUCHERS section and add USE NOW handler
old_voucher_block = """  // VOUCHERS
  else if (isVoucher) {
    if (isMember) {
      const vUrl = gatewayBaseUrl + '/api/v2/voucher_card/' + phone + '_' + Date.now() + '.png';
      mediaUrl = vUrl;
      hasMedia = true;
      fastOutput = '[MEDIA_IMAGE: ' + vUrl + ']\\nScan at counter to redeem voucher! ✨';
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }"""

new_voucher_block = """  // VOUCHERS (Show voucher card ticket first)
  else if (isVoucher) {
    if (isMember) {
      const vUrl = gatewayBaseUrl + '/api/v2/voucher_card/' + phone + '_' + Date.now() + '.png';
      mediaUrl = vUrl;
      hasMedia = true;
      fastOutput = '[MEDIA_IMAGE: ' + vUrl + ']\\nReply *USE NOW* to show your counter redemption barcode & QR code! 🎟️';
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }

  // USE NOW (Show Oasis Counter Redemption Pass with Barcode & QR Code)
  else if (isUseNow) {
    if (isMember) {
      const pUrl = gatewayBaseUrl + '/api/v2/voucher_pass/' + phone + '_pass_' + Date.now() + '.png';
      mediaUrl = pUrl;
      hasMedia = true;
      fastOutput = '[MEDIA_IMAGE: ' + pUrl + ']\\nScan at counter to redeem voucher! ✨';
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }"""

assert old_voucher_block in text, "old_voucher_block not found!"
text = text.replace(old_voucher_block, new_voucher_block, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated clf_code_current.js with Voucher Card -> USE NOW flow!")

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
