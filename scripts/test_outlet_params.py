import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        # Check all possible outlet query params on /outlet
        for q in [
            {},
            {'all': 1},
            {'list': 1},
            {'page': 1},
            {'per_page': 50},
            {'name': ''},
            {'name': '%'},
            {'name': 'a'},
            {'name': 'o'}
        ]:
            r = await client.get(f'{base_url}/outlet', params=q)
            print(f"params={q} -> status={r.status_code} body={r.text[:150]}")

asyncio.run(test())
