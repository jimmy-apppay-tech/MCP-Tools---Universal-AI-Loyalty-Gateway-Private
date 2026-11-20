with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update Member Financials at top:
old_fin = '''// Member Financials
const points = checkCRM.point_balance ?? 0;
const cashRebate = checkCRM.cash_rebate_value || 'RM 0.00';
const vouchersCount = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers.length : (checkCRM.active_vouchers ?? 0);'''

new_fin = '''// Member Financials
const points = checkCRM.point_balance ?? 0;
const walletBalance = checkCRM.wallet_balance_formatted || (checkCRM.wallet_balance !== undefined ? `RM ${Number(checkCRM.wallet_balance).toFixed(2)}` : 'RM 0.00');
const vouchersCount = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers.length : (checkCRM.active_vouchers ?? checkCRM.vouchers_count ?? 0);'''

assert old_fin in code, "old_fin not found!"
code = code.replace(old_fin, new_fin, 1)

# 2. Update isBalance fastOutput:
old_bal = '''  // POINTS & BALANCE
  else if (isBalance) {
    if (isMember) {
      fastOutput = `Here is your reward balance, ${memberName}! 🌟\\n\\n🪙 *Points:* ${points} pts\\n💵 *Cash Rebate:* ${cashRebate}\\n🎟️ *Active Vouchers:* ${vouchersCount}`;
    } else {
      fastOutput = `You're currently browsing as a guest! Reply *Sign up* anytime to earn points and vouchers on every visit. ✨`;
    }
    isFastPath = true;
  }'''

new_bal = '''  // POINTS & WALLET BALANCE
  else if (isBalance) {
    if (isMember) {
      fastOutput = `Here is your account balance, ${memberName}! 🌟\\n\\n💳 *Wallet Balance:* ${walletBalance}\\n🪙 *Points:* ${points} pts\\n🎟️ *Active Vouchers:* ${vouchersCount}\\n\\n(Reply *QR* to show your counter pass, or ask *History* for recent top-ups).`;
    } else {
      fastOutput = `You're currently browsing as a guest! Reply *Sign up* anytime to earn points and top up your wallet. ✨`;
    }
    isFastPath = true;
  }'''

assert old_bal in code, "old_bal not found!"
code = code.replace(old_bal, new_bal, 1)

# 3. Add History Intent detection:
# In intents:
old_intent = '''const isProfileView = (norm === 'profile' || norm === 'profil' || norm === 'maklumat');'''
new_intent = '''const isProfileView = (norm === 'profile' || norm === 'profil' || norm === 'maklumat');
const isHistory = isMember && hasWord('history', 'rekod', 'transaksi', 'transaction', 'topup history', 'spend history', 'point history', 'sejarah');'''

assert old_intent in code, "old_intent not found!"
code = code.replace(old_intent, new_intent, 1)

# In anyIntent:
old_any = '''const anyIntent = (isGreeting || isBalance || isVoucher || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);'''
new_any = '''const anyIntent = (isGreeting || isBalance || isHistory || isVoucher || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);'''

assert old_any in code, "old_any not found!"
code = code.replace(old_any, new_any, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(code)

print("Classifier code updated with Wallet Balance and History intent!")

# Deploy to n8n
import requests, re
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for node in wf.get('nodes', []):
    if node.get('name') == 'Unified Intent & Registration Classifier':
        node['parameters']['jsCode'] = code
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
