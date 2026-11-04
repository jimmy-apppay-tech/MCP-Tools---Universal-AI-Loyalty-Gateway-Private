import asyncio, json, os, sys
base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)
from app.services.crm_client import crm_client
import httpx

async def test():
    token = crm_client.api_key
    async with httpx.AsyncClient() as client:
        for p in range(1, 10):
            r = await client.get(f"{crm_client.base_url}/search/user", headers={"apikey": token}, params={"keyword": "0A", "page": p})
            data = r.json().get("users", {})
            users = data.get("data", [])
            if not users:
                break
            for u in users:
                if u.get("qr_code"):
                    print(f"UID {u.get('id')}: {u.get('referral_code')} -> {u.get('qr_code')}")

if __name__ == "__main__":
    asyncio.run(test())
