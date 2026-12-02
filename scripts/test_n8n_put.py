import os
import asyncio, sys, os, httpx

async def test():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        wfid = wf['id']
        payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        r2 = await client.put(f'https://n8n.app360.my/api/v1/workflows/{wfid}', headers=headers, json=payload)
        print('Update status:', r2.status_code, r2.text[:300])

asyncio.run(test())
