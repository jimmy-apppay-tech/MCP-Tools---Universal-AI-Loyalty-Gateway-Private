import os
import asyncio, httpx, json

async def check():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        hardcoded_terms = ['seremban', 'wisma', 'city explorer', 'oasis', 'd13-3a', '70300', '601-6110']
        print(f"=== Scanning {len(wf.get('nodes', []))} nodes in n8n ===")
        for n in wf.get('nodes', []):
            name = n['name']
            content = json.dumps(n.get('parameters', {}))
            matches = [term for term in hardcoded_terms if term in content.lower()]
            if matches:
                print(f"Node: '{name}' matched: {matches}")

asyncio.run(check())
