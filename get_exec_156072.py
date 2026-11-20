import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
r = requests.get('https://n8n.app360.my/api/v1/executions/156072?includeData=true', headers=headers)
data = r.json()
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/exec_156072_full.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

run_data = data.get('data', {}).get('resultData', {}).get('runData', {})
print("Keys in runData:", list(run_data.keys()))
for node_name in ['Parse Media & Message', 'Has QR Media?', 'Send WhatsApp QR Image', 'Send WhatsApp Reply']:
    if node_name in run_data:
        print(f"\n--- {node_name} ---")
        print(json.dumps(run_data[node_name], indent=2)[:500])
