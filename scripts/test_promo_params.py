import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        # Check /post/promo and its parameters
        for q in [
            {},
            {'category_id': 12},
            {'categoryId': 12},
            {'category': 12},
            {'category_id': '12'},
            {'type': 'promo'}
        ]:
            r = await client.get(f'{base_url}/post/promo', params=q)
            data = r.json()
            posts = data.get('posts', {}).get('data', [])
            print(f"params={q} -> total returned: {len(posts)}")
            if posts:
                print(f"  First post title: '{posts[0].get('title')}', cat_id: {posts[0].get('category_id')}")

asyncio.run(test())
