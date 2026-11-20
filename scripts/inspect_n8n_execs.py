import asyncio, sys, os, httpx, json

async def test():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/executions?limit=30', headers=headers)
        data = r.json().get('data', [])
        for ex in data:
            eid = ex.get('id')
            r2 = await client.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
            runData = r2.json().get('data', {}).get('resultData', {}).get('runData', {})
            if 'Extract Dynamic User' in runData:
                u_node = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json']
                user_text = u_node.get('userText')
                print(f"Execution {eid}: User text = '{user_text}'")
                for k in runData:
                    if 'agent' in k.lower() or 'tool' in k.lower():
                        print(f"   Node: {k}")
                        # let's see tool output or agent error
                        node_items = runData[k][0].get('data', {}).get('main', [[]])[0]
                        if node_items:
                            print(f"     Output preview: {str(node_items[0].get('json', {}))[:200]}")
                print("-" * 50)

asyncio.run(test())
