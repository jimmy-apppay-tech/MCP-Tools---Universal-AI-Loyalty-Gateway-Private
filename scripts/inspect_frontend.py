import sys, os, asyncio, json, httpx
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.services.tenant_manager import tenant_manager

async def test():
    # Let's inspect the web app: https://oasis.member.app360.my
    # Usually SPA has bundle files: index.html -> app.js or chunk-vendors.js
    async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
        r = await client.get('https://oasis.member.app360.my/')
        print('Front page status:', r.status_code)
        text = r.text
        import re
        scripts = re.findall(r'src=["\']([^"\']+\.js[^"\']*)["\']', text)
        print('JS scripts found:', scripts)

asyncio.run(test())
