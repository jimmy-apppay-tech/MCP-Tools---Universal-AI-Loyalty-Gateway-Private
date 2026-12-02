import os
import asyncio, httpx, json

async def check():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=25', headers=headers)
        for e in r.json().get('data', []):
            eid = e['id']
            r2 = await client.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
            runData = r2.json().get('data', {}).get('resultData', {}).get('runData', {})
            user_node = runData.get('Extract Dynamic User')
            if user_node:
                msg = user_node[0]['data']['main'][0][0]['json'].get('userText')
                p = runData.get('Parse Media & Message')
                ans = p[0]['data']['main'][0][0]['json'].get('text') if p else 'N/A'
                print(f"EID {eid} | User: '{msg}' | Bot: '{ans[:90]}...'")

asyncio.run(check())
