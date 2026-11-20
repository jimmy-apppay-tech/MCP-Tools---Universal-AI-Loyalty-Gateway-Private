import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

# Check if a workflow named "CRM Top-up & Points Webhook Notifier" already exists
res = requests.get('https://n8n.app360.my/api/v1/workflows', headers=headers).json()
existing_id = None
for wf in res.get('data', []):
    if 'Top-up' in wf.get('name', '') or 'Points Webhook' in wf.get('name', ''):
        existing_id = wf.get('id')
        print(f"Found existing notifier workflow: {existing_id}")
        break

notify_wf = {
    "name": "Loyalty CRM Proactive Event Notifier (Top-up & Points)",
    "nodes": [
        {
            "parameters": {
                "httpMethod": "POST",
                "path": "crm-loyalty-notification",
                "responseMode": "responseNode",
                "options": {}
            },
            "id": "webhook-trigger",
            "name": "CRM Event Webhook Trigger",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 2,
            "position": [200, 300],
            "webhookId": "crm-loyalty-notification"
        },
        {
            "parameters": {
                "jsCode": """// ============================================================================
// Format Proactive Loyalty Notification (Top-up & Points)
// ============================================================================

const body = $json.body || $json;
const eventType = String(body.event || body.type || 'topup').toLowerCase();
const phone = String(body.phone || body.contact || body.user_id || '').replace(/\\D/g, '');
const memberName = body.member_name || body.fullname || 'Valued Member';
const amount = body.amount !== undefined ? (typeof body.amount === 'number' ? body.amount.toFixed(2) : String(body.amount)) : null;
const currency = body.currency || 'RM';
const points = body.points !== undefined ? body.points : null;
const newBalance = body.new_balance || body.balance || null;
const refNo = body.reference_no || body.ref_no || body.invoice_no || null;

if (!phone || phone.length < 8) {
  return [{ json: { error: 'Invalid or missing phone number', success: false } }];
}

let notificationText = '';

if (eventType.includes('topup') || eventType.includes('wallet') || eventType.includes('reload')) {
  notificationText = `Payment Received! 💳✨\\n\\nDear ${memberName}, your top-up of *${currency} ${amount || '0.00'}* was successful!`;
  if (newBalance !== null) {
    notificationText += `\\n• Current Balance: *${currency} ${Number(newBalance).toFixed(2)}*`;
  }
  if (refNo) {
    notificationText += `\\n• Reference: \`${refNo}\``;
  }
  notificationText += `\\n\\nReply *QR* anytime to view your counter pass. Thank you! 😊`;
} else if (eventType.includes('point') || eventType.includes('reward')) {
  notificationText = `Points Updated! 🪙✨\\n\\nDear ${memberName}, you've earned *+${points || 0} Points*!`;
  if (newBalance !== null || body.point_balance !== undefined) {
    notificationText += `\\n• Total Points: *${body.point_balance ?? points} pts*`;
  }
  if (refNo) {
    notificationText += `\\n• Receipt Ref: \`${refNo}\``;
  }
  notificationText += `\\n\\nReply *Balance* to view your full rewards wallet. Thank you! 😊`;
} else {
  // Generic transaction update
  notificationText = `Account Update ✨\\n\\nDear ${memberName}, your transaction of *${currency} ${amount || '0.00'}* has been recorded.`;
  if (newBalance !== null) {
    notificationText += `\\n• Balance: *${currency} ${Number(newBalance).toFixed(2)}*`;
  }
  notificationText += `\\n\\nReply *Menu* for options. Thank you!`;
}

return [{
  json: {
    phone,
    text: notificationText,
    success: true,
    eventType
  }
}];"""
            },
            "id": "format-notification",
            "name": "Format Proactive Message",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [420, 300]
        },
        {
            "parameters": {
                "operation": "send",
                "phoneNumberId": "1006055039251769",
                "recipientPhoneNumber": "={{ $json.phone }}",
                "textBody": "={{ $json.text }}",
                "additionalFields": {}
            },
            "id": "send-wa-notification",
            "name": "Send WhatsApp Notification",
            "type": "n8n-nodes-base.whatsApp",
            "typeVersion": 1,
            "position": [640, 300],
            "credentials": {
                "whatsAppApi": {
                    "id": "IgC9UgfbyTpmxFhN",
                    "name": "app360"
                }
            }
        },
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={\n  \"status\": \"success\",\n  \"message\": \"Notification dispatched to WhatsApp!\",\n  \"recipient\": \"{{ $('Format Proactive Message').item.json.phone }}\"\n}",
                "options": {}
            },
            "id": "respond-to-webhook",
            "name": "Respond to CRM Webhook",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [860, 300]
        }
    ],
    "connections": {
        "CRM Event Webhook Trigger": {
            "main": [
                [
                    {
                        "node": "Format Proactive Message",
                        "type": "main",
                        "index": 0
                    }
                ]
            ]
        },
        "Format Proactive Message": {
            "main": [
                [
                    {
                        "node": "Send WhatsApp Notification",
                        "type": "main",
                        "index": 0
                    }
                ]
            ]
        },
        "Send WhatsApp Notification": {
            "main": [
                [
                    {
                        "node": "Respond to CRM Webhook",
                        "type": "main",
                        "index": 0
                    }
                ]
            ]
        }
    },
    "settings": {
        "executionOrder": "v1"
    }
}

if existing_id:
    res = requests.put(f'https://n8n.app360.my/api/v1/workflows/{existing_id}', headers=headers, json=notify_wf)
    print('Update status:', res.status_code)
    act = requests.post(f'https://n8n.app360.my/api/v1/workflows/{existing_id}/activate', headers=headers)
    print('Activate status:', act.status_code)
else:
    res = requests.post('https://n8n.app360.my/api/v1/workflows', headers=headers, json=notify_wf)
    print('Create status:', res.status_code)
    if res.status_code in [200, 201]:
        new_id = res.json().get('id')
        act = requests.post(f'https://n8n.app360.my/api/v1/workflows/{new_id}/activate', headers=headers)
        print(f'Activated workflow {new_id}:', act.status_code)
