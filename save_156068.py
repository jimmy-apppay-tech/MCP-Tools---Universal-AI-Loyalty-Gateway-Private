import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
r = requests.get('https://n8n.app360.my/api/v1/executions/156068?includeData=true', headers=headers)
data = r.json()
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/exec_156068_full.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

run_data = data.get('data', {}).get('resultData', {}).get('runData', {})
print("156068 nodes executed:", list(run_data.keys()))
fp = run_data.get('Is Fast-Path?')
if fp:
    print("Is Fast-Path?:", json.dumps(fp[0].get('data', {}), indent=2))
pm = run_data.get('Parse Media & Message')
if pm:
    print("PM source:", json.dumps(pm[0].get('source', []), indent=2))
    print("PM output:", json.dumps(pm[0].get('data', {}), indent=2))
