import asyncio, json
from app.services.tenant_manager import tenant_manager

async def test():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        client = driver._get_pooled_client()
        headers = driver._build_auth_headers()
        base_url = driver.base_url.rstrip('/')
        for tid in [32, 46, 49, 47, 50, 51]:
            res = await client.get(f"{base_url}/client/member-tier/{tid}", headers=headers)
            print(f"Status for {tid}: {res.status_code}")
            if res.status_code == 200:
                print(f"Body for {tid}: {res.text[:400]}")

asyncio.run(test())
