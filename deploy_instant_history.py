with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Look for // POINTS & WALLET BALANCE and add // TRANSACTION & TOP-UP HISTORY
old_balance_block = """  // POINTS & WALLET BALANCE
  else if (isBalance) {
    if (isMember) {
      fastOutput = `Here is your account balance, ${memberName}! 🌟\\n\\n💳 *Wallet Balance:* ${walletBalance}\\n🪙 *Points:* ${points} pts\\n🎟️ *Active Vouchers:* ${vouchersCount}\\n\\n(Reply *QR* to show your counter pass, or ask *History* for recent top-ups).`;
    } else {
      fastOutput = `You're currently browsing as a guest! Reply *Sign up* anytime to earn points and top up your wallet. ✨`;
    }
    isFastPath = true;
  }"""

new_balance_and_history_block = """  // POINTS & WALLET BALANCE
  else if (isBalance) {
    if (isMember) {
      fastOutput = `Here is your account balance, ${memberName}! 🌟\\n\\n💳 *Wallet Balance:* ${walletBalance}\\n🪙 *Points:* ${points} pts\\n🎟️ *Active Vouchers:* ${vouchersCount}\\n\\n(Reply *QR* to show your counter pass, or ask *History* for recent top-ups).`;
    } else {
      fastOutput = `You're currently browsing as a guest! Reply *Sign up* anytime to earn points and top up your wallet. ✨`;
    }
    isFastPath = true;
  }

  // TRANSACTION & TOP-UP HISTORY
  else if (isHistory) {
    if (isMember) {
      const txs = Array.isArray(checkCRM.recent_transactions) ? checkCRM.recent_transactions : [];
      if (txs.length > 0) {
        const txLines = txs.slice(0, 5).map(t => `• ${t.date}: ${t.message}`).join('\\n');
        fastOutput = `Here are your recent transactions, ${memberName}! 📋\\n\\n${txLines}\\n\\n💳 Current Wallet Balance: *${walletBalance}*\\n🪙 Total Points: *${points} pts*`;
      } else {
        fastOutput = `Here is your account status, ${memberName}:\\n\\n💳 Current Wallet Balance: *${walletBalance}*\\n🪙 Total Points: *${points} pts*\\n\\nNo recent transactions found on record.`;
      }
    } else {
      fastOutput = `Transaction history is exclusive to registered members! Reply *Sign up* to activate your membership. ✨`;
    }
    isFastPath = true;
  }"""

assert old_balance_block in text, "old_balance_block not found!"
text = text.replace(old_balance_block, new_balance_and_history_block, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(text)

print("clf_code_current.js updated with instant FastPath History!")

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
