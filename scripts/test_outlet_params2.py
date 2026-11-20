import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    # Let's test if there is any parameter on /outlet that returns array or details
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        for p in [
            {'details': 1},
            {'full': 1},
            {'with': 'details'},
            {'include': 'address'},
            {'all': 'true'},
            {'type': 'all'},
            {'status': 'active'}
        ]:
            r = await client.get(f'{base_url}/outlet', params=p)
            print(f"GET /outlet with {p} -> {r.text.strip()}")

asyncio.run(test())
