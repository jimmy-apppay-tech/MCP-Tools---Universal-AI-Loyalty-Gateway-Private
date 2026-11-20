import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        # Check /post/promo with post details or slug or id
        r = await client.get(f'{base_url}/post/promo')
        for p in r.json().get('posts', {}).get('data', []):
            if any(term in str(p).lower() for term in ['outlet', 'branch', 'store', 'location', 'address', 'cawangan']):
                print("Found match in promo:", p.get('id'), p.get('title'))
        
        # Check /post/info
        r2 = await client.get(f'{base_url}/post/info')
        for p in r2.json().get('posts', {}).get('data', []):
            if any(term in str(p).lower() for term in ['outlet', 'branch', 'store', 'location', 'address', 'cawangan']):
                print("Found match in info post:", p.get('id'), p.get('title'))

asyncio.run(test())
