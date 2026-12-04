import time
import random
import hashlib
import httpx
import asyncio

async def test_fetch():
    api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_API_KEY", "")
    license_key = "5012c3d895e6d7d9a9d4bdd387322c7ff2c24274"
    path = "user/outlets"

    now_sec = time.time() + 14400
    exp_hex = hex(round(now_sec))[2:]
    rand_hex = hex(round(random.random() * (2**32 - 1)))[2:]

    ne = hashlib.sha1((rand_hex + api_key).encode("utf-8")).hexdigest()
    he = hashlib.sha1((path + api_key).encode("utf-8")).hexdigest()
    sig = hashlib.sha256((he + ne + exp_hex + api_key).encode("utf-8")).hexdigest()
    crm_token = ne + sig + exp_hex

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain",
        "license_key": license_key,
        "apikey": crm_token,
        "token": crm_token,
        "platform": "web"
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(f"https://oasis.api.app360.my/{path}?limit=100&page=1", headers=headers)
        data = res.json()
        outlets = data.get("outlets", [])
        print("Success! Fetched count:", len(outlets))
        for o in outlets[:5]:
            print(f"- {o.get('name')}: City={o.get('city')}, State={o.get('state', {}).get('name')}")

asyncio.run(test_fetch())
