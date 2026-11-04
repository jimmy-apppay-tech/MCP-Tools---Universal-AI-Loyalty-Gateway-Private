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
        r = await client.get(url, headers={"apikey": token}, params={"keyword": "0A"})
        users = r.json().get("users", {}).get("data", [])
        print(f"Found {len(users)} users matching '0A':")
        for u in users[:5]:
            print(f"ID {u.get('id')} ({u.get('fullname')}): referral={u.get('referral_code')} | qr={u.get('qr_code')}")

if __name__ == "__main__":
    asyncio.run(test())
