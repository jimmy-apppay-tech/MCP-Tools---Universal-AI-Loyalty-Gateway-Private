import requests
import json

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

# -------------------------------------------------------------
# Quick Win B: Smart Debounce (Skip wait on clear single commands)
# -------------------------------------------------------------
deb = next(n for n in wf['nodes'] if n['name'] == 'Debounce Inbound Buffer')

# We calculate waitSeconds dynamically:
# If user text matches clean single commands (qr, card, points, balance, menu, reset, cancel, vouchers, stamp, use now) -> 0.0s!
# Otherwise, normal multi-bubble text -> 1.5s
smart_json_body = '''={\n  "phone": "{{ $json.senderPhone }}",\n  "senderPhone": "{{ $json.senderPhone }}",\n  "userText": "{{ $json.userText }}",\n  "messageId": "{{ $json.messageId }}",\n  "gatewayBaseUrl": "{{ $json.gatewayBaseUrl }}",\n  "gatewayUrl": "{{ $json.gatewayUrl }}",\n  "senderName": "{{ $json.senderName }}",\n  "currentHour": {{ $json.currentHour }},\n  "currentMonth": {{ $json.currentMonth }},\n  "timeOfDay": "{{ $json.timeOfDay }}",\n  "mealContext": "{{ $json.mealContext }}",\n  "userLocation": {{ JSON.stringify($json.userLocation) }},\n  "waitSeconds": {{ /^(?:qr|card|points|point|balance|menu|help|reset|cancel|batal|vouchers|voucher|stamp|stamps|use\\s*now|1234|\\d{4})$/i.test(($json.userText || \'\').trim()) ? 0.0 : 1.5 }}\n}'''

deb['parameters']['jsonBody'] = smart_json_body
print("Updated Debounce Inbound Buffer with Smart Zero-Wait!")

# -------------------------------------------------------------
# Quick Win C: Narrow the Fallback Agent
# -------------------------------------------------------------
agent = next(n for n in wf['nodes'] if n['name'] == 'Loyalty Agent')
agent['parameters']['options']['maxIterations'] = 3
print("Narrowed Loyalty Agent maxIterations to 3!")

# -------------------------------------------------------------
# Quick Win A: Bubble Cadence (0.5s instead of 1.0s)
# -------------------------------------------------------------
wait_node = next(n for n in wf['nodes'] if n['name'] == 'Wait 1s')
wait_node['parameters']['amount'] = 0.5
print("Reduced bubble loop wait time to 0.5s (twice as fast)!")

# Update in n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Pushed quick wins to n8n workflow! Status:", res_put.status_code)
