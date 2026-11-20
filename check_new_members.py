import asyncio
from app.services.tenant_manager import tenant_manager

async def test():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        user = await driver.call_endpoint('search_user', query_params={'page': 1})
        for u in user.get('users', {}).get('data', [])[:10]:
            print(f"ID {u.get('id')} ({u.get('fullname')}) created {u.get('created_at')}: tier_id={u.get('tier_id')}")

asyncio.run(test())
