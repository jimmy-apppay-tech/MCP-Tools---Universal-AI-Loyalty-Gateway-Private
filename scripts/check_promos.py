import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        r = await client.get(f'{base_url}/post/promo')
        d = r.json()
        posts = d.get('posts', {}).get('data', [])
        print(f"Total posts in /post/promo: {len(posts)}")
        for p in posts:
            cat_name = p.get('category', {}).get('name') if isinstance(p.get('category'), dict) else 'N/A'
            print(f"ID: {p.get('id')} | Title: {p.get('title')} | CatID: {p.get('category_id')} | CatName: {cat_name}")

asyncio.run(test())
