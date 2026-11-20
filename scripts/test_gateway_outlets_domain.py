import asyncio
import sys
import os

# add gateway directory to sys.path
sys.path.insert(0, r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway")

from app.mcp.domains.outlets import execute

async def main():
    print("Testing store_list_outlets execute() with no filter:")
    res = await execute()
    print("Status:", res.get("status"))
    print("Total outlets found:", res.get("total_outlets_found"))
    for o in res.get("outlets", [])[:5]:
        print(f"  - {o.get('outlet_name')} | City: {o.get('city')} | State: {o.get('state')}")

    print("\nTesting filter: state_or_city='Selangor'")
    selangor = await execute(state_or_city="Selangor")
    print("Selangor count:", selangor.get("total_outlets_found"))
    for o in selangor.get("outlets", []):
        print(f"  - {o.get('outlet_name')} | City: {o.get('city')}")

    print("\nTesting filter: state_or_city='Bukit Jalil'")
    bj = await execute(state_or_city="Bukit Jalil")
    print("Bukit Jalil count:", bj.get("total_outlets_found"))
    for o in bj.get("outlets", []):
        print(f"  - {o.get('outlet_name')} | City: {o.get('city')} | State: {o.get('state')}")

asyncio.run(main())
