import asyncio, json
from app.services.tenant_manager import tenant_manager

async def test():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        client = driver._client
        headers = driver._build_auth_headers()
        base_url = driver.base_url.rstrip('/')
        for tid in [32, 46, 49, 47, 50, 51]:
            try:
                res = await client.get(f"{base_url}/client/member-tier/{tid}", headers=headers)
                if res.status_code == 200:
                    data = res.json().get('result', {})
                    print(f"=== Tier {tid}: {data.get('name')} ===")
                    print("  all keys:", list(data.keys()))
                    for k in ['conditions', 'rules', 'requirement', 'criteria', 'settings', 'spend', 'points', 'manual_assign']:
                        if k in data:
                            print(f"  {k}: {data.get(k)}")
                else:
                    print(f"Tier {tid} status code: {res.status_code}")
            except Exception as e:
                print(f"Error for tier {tid}: {e}")

asyncio.run(test())
