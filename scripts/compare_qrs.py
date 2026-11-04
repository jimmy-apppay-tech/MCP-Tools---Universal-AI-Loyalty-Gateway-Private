import asyncio, json, os, sys
base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)
from app.services.crm_client import crm_client
import httpx

async def test():
    token = crm_client.api_key
    async with httpx.AsyncClient() as client:
        for i in [11401, 11402, 11403, 11404, 11405, 11410, 11421]:
            r = await client.get(f"{crm_client.base_url}/details/user/{i}", headers={"apikey": token})
            u = r.json().get("user", {})
            print(f"{i}: referral={u.get('referral_code')} | qr={u.get('qr_code')}")

if __name__ == "__main__":
    asyncio.run(test())
