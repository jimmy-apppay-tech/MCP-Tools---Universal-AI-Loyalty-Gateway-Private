import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        # Check /details/staff/1 or /search/user with keyword to see if any outlet details are attached to merchant staff
        for path in ['/details/staff/1', '/details/staff/2', '/member/types', '/state', '/country']:
            r = await client.get(f'{base_url}{path}')
            print(f"{path} -> status={r.status_code}")
            try:
                print(json.dumps(r.json(), indent=2)[:300])
            except Exception:
                print(r.text[:150])

asyncio.run(test())
