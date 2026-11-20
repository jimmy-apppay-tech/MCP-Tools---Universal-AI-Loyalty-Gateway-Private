import asyncio, sys, os, httpx

async def audit_n8n():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        print('Total nodes in workflow:', len(wf['nodes']))
        conns = wf.get('connections', {})
        
        # Check all Code nodes and what they do
        code_nodes = [n for n in wf['nodes'] if n.get('type') == 'n8n-nodes-base.code']
        print(f"Code nodes ({len(code_nodes)}):")
        for cn in code_nodes:
            incoming = [k for k, v in conns.items() if any(t.get('node') == cn['name'] for m in v.get('main', []) for t in m)]
            outgoing = [t.get('node') for m in conns.get(cn['name'], {}).get('main', []) for t in m]
            print(f"  - '{cn['name']}': incoming={incoming}, outgoing={outgoing}")

asyncio.run(audit_n8n())
