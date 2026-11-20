import asyncio
from app.services.tenant_manager import tenant_manager

async def test():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        user = await driver.call_endpoint('search_user', query_params={'phone': '601130516004'})
        for u in user.get('users', {}).get('data', []):
            if u.get('id') in [11431, 11432, 11433, 11434]:
                print(f"ID {u.get('id')} ({u.get('fullname')}): tier_id={u.get('tier_id')}, tier_manual_assign={u.get('tier_manual_assign')}")

asyncio.run(test())
