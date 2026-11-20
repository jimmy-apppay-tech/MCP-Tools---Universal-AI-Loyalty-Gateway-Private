import asyncio
from app.services.tenant_manager import tenant_manager
from app.mcp.domains.outlets import fetch_dynamic_crm_outlets

async def test():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        outlets = await fetch_dynamic_crm_outlets(driver)
        print('Total outlets fetched:', len(outlets))
        for o in outlets:
            print(f"- {o.get('name')}: lat={o.get('latitude')}, lng={o.get('longitude')}, address={o.get('address')[:40]}...")

asyncio.run(test())
