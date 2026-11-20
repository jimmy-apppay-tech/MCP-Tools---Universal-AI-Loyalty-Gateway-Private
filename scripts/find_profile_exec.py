import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/executions?limit=60', headers=headers)
execs = res.json().get('data', [])

for ex in execs:
    eid = ex.get('id')
    r_det = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = r_det.get('data', {}).get('resultData', {}).get('runData', {})
    
    txt = json.dumps(runData)
    if 'Jimmy Shaw' in txt or 'Change my name' in txt or '11431' in txt and 'profile' in txt.lower():
        print(f"=== Found Exec {eid} ===")
        # check what nodes ran
        print("Nodes:", list(runData.keys()))
        if 'Member Agent (WhatsApp)' in runData:
            agent_runs = runData['Member Agent (WhatsApp)'][0]['data']['main'][0]
            print("Agent Output:", json.dumps(agent_runs[0]['json'])[:300])
        if 'Member MCP Tool' in runData:
            tool_runs = runData['Member MCP Tool']
            print("MCP Tool called!", json.dumps(tool_runs)[:300])
        if 'Direct Update CRM Profile' in runData:
            print("Direct Update CRM ran!")
