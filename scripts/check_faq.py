import asyncio, json, os, sys
base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)
from app.services.tenant_manager import tenant_manager

async def test():
    driver = tenant_manager.get_driver()
    raw_faq = await driver.call_endpoint('faq_and_info')
    posts = raw_faq.get('posts', {}).get('data', [])
    for p in posts:
        print(f"ID: {p.get('id')} | Title: {p.get('title')}")
        content = p.get('content') or ''
        print("   Snippet:", content[:200])

if __name__ == "__main__":
    asyncio.run(test())
