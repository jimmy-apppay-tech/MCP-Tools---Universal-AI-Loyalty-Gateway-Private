import asyncio
import yaml
import httpx

async def test_fetch():
    with open('config/crm/app360.yaml') as f:
        cfg = yaml.safe_load(f)
        
    base_url = cfg['provider']['base_url']
    apikey = cfg['provider']['auth']['default_token']
    headers = {'apikey': apikey, 'Accept': 'application/json'}
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. Fetch categories
        r = await client.get(f"{base_url}/outlet_categories", headers=headers)
        cats = r.json().get('outlet_categories', {}).get('data', [])
        
        tasks = []
        for c in cats:
            cid = c.get('id')
            tasks.append(client.get(f"{base_url}/outlet_category/{cid}", headers=headers))
            
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        outlets = []
        for resp in responses:
            if isinstance(resp, httpx.Response) and resp.status_code == 200:
                data = resp.json().get('outlet_category', {}).get('outlets', [])
                for o in data:
                    outlets.append({
                        "outlet_id": o.get("id"),
                        "outlet_name": o.get("name"),
                        "address": o.get("address") or o.get("address1") or "",
                        "city": o.get("city") or "",
                        "state": (o.get("state") or {}).get("name") if isinstance(o.get("state"), dict) else (o.get("state_code") or ""),
                        "contact_number": o.get("phone") or "",
                        "operating_hours": o.get("operating_hours") or "10:00 AM - 10:00 PM Daily",
                        "latitude": o.get("latitude"),
                        "longitude": o.get("longitude"),
                        "image_url": (o.get("image") or {}).get("src") if isinstance(o.get("image"), dict) else None
                    })
                    
        print(f"Fetched {len(outlets)} outlets successfully!")
        for o in outlets:
            print(o)

asyncio.run(test_fetch())
