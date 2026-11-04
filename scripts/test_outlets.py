import asyncio, json, os, sys
base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)
from app.services.crm_client import crm_client
import httpx

async def test():
    token = crm_client.api_key
    url = f"{crm_client.base_url}/outlet"
    async with httpx.AsyncClient() as client:
        for q in ["", "Puchong", "Kuala Lumpur", "Selangor", "HQ", "Main"]:
            params = {"name": q} if q else {}
            r = await client.get(url, headers={"apikey": token}, params=params)
            print(f"QUERY '{q}':", r.status_code, r.text.strip())

if __name__ == "__main__":
    asyncio.run(test())
