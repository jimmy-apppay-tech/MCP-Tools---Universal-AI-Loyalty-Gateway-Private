import os
import asyncio, sys, os, httpx

async def test():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        for n in wf.get('nodes', []):
            print(f"{n.get('name')} | {n.get('type')}")

asyncio.run(test())
