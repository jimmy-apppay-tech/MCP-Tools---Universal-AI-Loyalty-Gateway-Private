import asyncio, json
from app.services.tenant_manager import tenant_manager

async def test():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        client = driver.http_client
        for tid in [32, 46, 49, 47, 50, 51]:
            try:
                res = await client.get(f'/client/member-tier/{tid}')
                if res.status_code == 200:
                    data = res.json().get('result', {})
                    print(f"=== Tier {tid}: {data.get('name')} ===")
                    print("  sequence:", data.get('sequence'))
                    print("  rules/conditions:", json.dumps(data.get('rules') or data.get('conditions') or data.get('tier_rules') or data.get('criteria') or {}, indent=2))
                    # print all keys in data
                    print("  all keys:", list(data.keys()))
                else:
                    print(f"Tier {tid} status code:", res.status_code)
            except Exception as e:
                print(f"Error for tier {tid}: {e}")

asyncio.run(test())
