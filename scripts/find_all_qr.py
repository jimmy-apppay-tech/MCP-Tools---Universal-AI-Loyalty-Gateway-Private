import asyncio, json, os, sys
base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)
from app.services.crm_client import crm_client
import httpx

async def test():
    token = crm_client.api_key
    url = f"{crm_client.base_url}/search/user"
    async with httpx.AsyncClient() as client:
        for kw in ["0A2", "a", "e", "jimmy"]:
            r = await client.get(url, headers={"apikey": token}, params={"keyword": kw})
            users = r.json().get("users", {}).get("data", [])
            for u in users:
                if u.get("qr_code"):
                    print(f"ID {u.get('id')}: {u.get('qr_code')}")

if __name__ == "__main__":
    asyncio.run(test())
