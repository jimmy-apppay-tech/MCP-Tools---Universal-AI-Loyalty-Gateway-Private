import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver('app360')
    base_url = driver.base_url
    headers = driver.headers
    async with httpx.AsyncClient(headers=headers, timeout=10) as client:
        # Let's inspect /outlet responses with more queries or post requests
        r_post = await client.post(f'{base_url}/outlet', json={})
        print("POST /outlet ->", r_post.status_code, r_post.text[:200])

asyncio.run(test())
