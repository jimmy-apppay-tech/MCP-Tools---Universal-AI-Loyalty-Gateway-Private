import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        # 1. /campaign/search
        r_camp = await client.get(f'{base_url}/campaign/search')
        print("=== /campaign/search ===")
        print(json.dumps(r_camp.json().get('campaigns', {}).get('data', []), indent=2))

        # 2. /post/promo (Category 12)
        r_promo = await client.get(f'{base_url}/post/promo')
        print("=== /post/promo (Monthly Promotion cat 12) ===")
        promos_12 = [p for p in r_promo.json().get('posts', {}).get('data', []) if str(p.get('category_id')) == '12']
        for p in promos_12:
            print(f"ID: {p.get('id')}, Title: {p.get('title')}, URL: {p.get('url')}, Created: {p.get('created_at')}")

asyncio.run(test())
