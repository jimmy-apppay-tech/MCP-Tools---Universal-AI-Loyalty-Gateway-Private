import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
r = requests.get('https://n8n.app360.my/api/v1/executions/156073?includeData=true', headers=headers)
data = r.json()
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/exec_156073_full.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

run_data = data.get('data', {}).get('resultData', {}).get('runData', {})
print("156073 nodes:", list(run_data.keys()))
last_node = data.get('data', {}).get('resultData', {}).get('lastNodeExecuted')
print("Last node executed:", last_node)
err = data.get('data', {}).get('resultData', {}).get('error')
print("Error:", json.dumps(err, indent=2))
