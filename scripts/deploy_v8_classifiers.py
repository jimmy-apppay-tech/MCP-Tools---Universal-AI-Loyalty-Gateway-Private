import sys, os, asyncio, json, httpx

path_m = r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\scripts\updated_member_classifier_v8.js'
with open(path_m, 'r', encoding='utf-8') as f:
    code_m = f.read()

path_g = r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\scripts\updated_guest_classifier_v8.js'
with open(path_g, 'r', encoding='utf-8') as f:
    code_g = f.read()

N8N_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
WF_ID = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': N8N_KEY}

async def deploy():
    async with httpx.AsyncClient() as client:
        r = await client.get(f'https://n8n.app360.my/api/v1/workflows/{WF_ID}', headers=headers)
        wf = r.json()
        
        updated_nodes = 0
        for n in wf.get('nodes', []):
            if n.get('name') == 'Instant Intent Classifier':
                n['parameters']['jsCode'] = code_m
                updated_nodes += 1
                print('Updated Instant Intent Classifier (Member) with v8 code!')
            elif n.get('name') == 'Guest Intent Classifier':
                n['parameters']['jsCode'] = code_g
                updated_nodes += 1
                print('Updated Guest Intent Classifier (Guest) with v8 code!')
                
        if updated_nodes == 2:
            payload = {
                'name': wf['name'],
                'nodes': wf['nodes'],
                'connections': wf['connections'],
                'settings': wf.get('settings', {})
            }
            res = await client.put(f'https://n8n.app360.my/api/v1/workflows/{WF_ID}', headers=headers, json=payload)
            print('Workflow update status:', res.status_code)
            if res.status_code == 200:
                print('SUCCESSFULLY DEPLOYED V8 FAST-PATH CLASSIFIERS TO LIVE N8N!')
        else:
            print('Error: Could not find both classifiers in workflow!')

asyncio.run(deploy())
