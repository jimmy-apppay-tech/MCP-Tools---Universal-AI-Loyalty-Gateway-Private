import asyncio, json, os, sys
base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)
from app.services.crm_client import crm_client
import httpx

async def test():
    token = crm_client.api_key
    async with httpx.AsyncClient() as client:
        for i in range(11410, 11426):
            r = await client.get(f"{crm_client.base_url}/details/user/{i}", headers={"apikey": token})
            if r.status_code == 200:
                u = r.json().get("user", {})
                if u.get("qr_code"):
                    print(f"UID {u.get('id')} ({u.get('fullname')}): {u.get('referral_code')} -> {u.get('qr_code')}")

if __name__ == "__main__":
    asyncio.run(test())
