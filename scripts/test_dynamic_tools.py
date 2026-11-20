import sys, os, asyncio, json
sys.path.insert(0, r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
from app.mcp.domains.marketing import execute as exec_marketing
from app.mcp.domains.outlets import execute as exec_outlets

async def test():
    print("=== Testing Marketing Promotions & Campaigns ===")
    m_res = await exec_marketing(category="all", limit=3)
    print("Marketing keys:", list(m_res.keys()))
    print("Campaigns count:", len(m_res.get("campaigns", [])))
    for c in m_res.get("campaigns", []):
        print("  Campaign:", c.get("title"), "| Type:", c.get("type"))
    print("Promotions count:", len(m_res.get("promotions", [])))
    for p in m_res.get("promotions", []):
        print("  Promotion:", p.get("title"))

    print("\n=== Testing Outlets ===")
    o_res = await exec_outlets()
    print("Outlets status:", o_res.get("status"))
    print("Total found:", o_res.get("total_outlets_found"))
    print("Outlets page URL:", o_res.get("outlets_page_url"))
    print("Outlets list:", o_res.get("outlets"))

asyncio.run(test())
