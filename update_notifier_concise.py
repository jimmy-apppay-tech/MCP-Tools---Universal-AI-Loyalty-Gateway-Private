import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/4Az2oUPLJlqRC6yo', headers=headers).json()

new_js = r"""// ============================================================================
// Format Concise Loyalty Notifications (Top-up & Points)
// Short, clean, zero fluff
// ============================================================================

const body = $json.body || $json;
const eventType = String(body.event || body.type || 'topup').toLowerCase();
const phone = String(body.phone || body.contact || body.user_id || '').replace(/\D/g, '');
const amount = body.amount !== undefined ? (typeof body.amount === 'number' ? body.amount.toFixed(2) : String(body.amount)) : null;
const currency = body.currency || 'RM';
const points = body.points !== undefined ? body.points : null;
const newBalance = body.new_balance || body.balance || null;

if (!phone || phone.length < 8) {
  return [{ json: { error: 'Invalid or missing phone number', success: false } }];
}

let notificationText = '';

if (eventType.includes('topup') || eventType.includes('wallet') || eventType.includes('reload')) {
  notificationText = `You have successfully top up ${currency} ${amount || '0.00'} credit.`;
  if (newBalance !== null) {
    notificationText += ` Current balance: ${currency} ${Number(newBalance).toFixed(2)}.`;
  }
} else if (eventType.includes('point') || eventType.includes('reward')) {
  notificationText = `You have earned +${points || 0} points.`;
  if (body.point_balance !== undefined) {
    notificationText += ` Total points: ${body.point_balance}.`;
  }
} else {
  notificationText = `Transaction of ${currency} ${amount || '0.00'} recorded.`;
  if (newBalance !== null) {
    notificationText += ` Balance: ${currency} ${Number(newBalance).toFixed(2)}.`;
  }
}

return [{
  json: {
    phone,
    text: notificationText,
    success: true,
    eventType
  }
}];"""

for n in wf.get('nodes', []):
    if n.get('name') == 'Format Proactive Message':
        n['parameters']['jsCode'] = new_js
        print('Updated Format Proactive Message with concise short templates')
        break

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/4Az2oUPLJlqRC6yo', headers=headers, json=clean_payload)
print('Save status:', res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/4Az2oUPLJlqRC6yo/activate', headers=headers)
print('Activate status:', act.status_code)
