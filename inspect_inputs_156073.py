import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/exec_156073_full.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

run_data = data.get('data', {}).get('resultData', {}).get('runData', {})

agent = run_data.get('Loyalty Concierge Agent')
if agent:
    print("Loyalty Concierge Agent output:")
    print(json.dumps(agent[0].get('data', {}).get('main', []), indent=2))

fast = run_data.get('Is Fast-Path?')
if fast:
    print("Is Fast-Path?:")
    print(json.dumps(fast[0].get('data', {}), indent=2))

classifier = run_data.get('Unified Intent & Registration Classifier')
if classifier:
    print("Unified Intent Classifier:")
    print(json.dumps(classifier[0].get('data', {}).get('main', []), indent=2))
