import sys, os
sys.path.insert(0, os.path.abspath("."))
from app.services.tenant_manager import tenant_manager
import asyncio
import json

async def run():
    driver = tenant_manager.get_driver()
    client = driver._get_pooled_client()
    tests = [
        {'keyword': '601130516004'},
        {'keyword': '11469'},
        {'keyword': 'noop'},
        {'keyword': 'Jimmy'},
    ]
    for p in tests:
        r = await client.get('https://oasis.api.app360.my/client/search/user', headers=driver.headers, params=p)
        data = r.json()
        users = data.get('users', {}).get('data', [])
        ids = [u.get('id') for u in users]
        print(f"Param {p} -> first 5 user IDs: {ids[:5]}, Total: {data.get('users', {}).get('total')}")

asyncio.run(run())
