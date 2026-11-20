import asyncio
from app.services.tenant_manager import tenant_manager

async def test_vouchers():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        res = await driver.call_and_map('user_vouchers', query_params={'user_id': 11469, 'limit': 20})
        records = res.get('records', [])
        print(f"Total vouchers returned: {len(records)}")
        for r in records:
            print(f"- ID: {r.get('id')}, title: {r.get('title')}, status: {r.get('status')}, expires_at: {r.get('expires_at')}")

if __name__ == '__main__':
    asyncio.run(test_vouchers())
