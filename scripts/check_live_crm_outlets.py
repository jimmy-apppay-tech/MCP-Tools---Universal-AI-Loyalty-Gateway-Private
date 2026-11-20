import requests

url = 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/mcp_runner'
res = requests.post(url, json={
    'tool': 'manage_member_account',
    'args': {'action': 'check_availability', 'user_id': '601130516004'}
}).json()

print('Live Outlets returned by CRM:')
for o in res.get('outlets', []):
    print(o)
