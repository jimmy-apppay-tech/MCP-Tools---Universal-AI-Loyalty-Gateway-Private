import requests

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}

# Check /client/outlet_categories
cat_res = requests.get('https://oasis.api.app360.my/client/outlet_categories', headers=headers)
categories = cat_res.json().get('outlet_categories', {}).get('data', [])

all_outlets = []
for c in categories:
    cid = c.get('id')
    c_outlets_count = c.get('outlets_count', 0)
    if c_outlets_count > 0 or True:
        det = requests.get(f'https://oasis.api.app360.my/client/outlet_category/{cid}', headers=headers).json()
        outs = det.get('outlet_category', {}).get('outlets', [])
        for o in outs:
            all_outlets.append(o)

print(f"Total outlets found: {len(all_outlets)}")
for o in all_outlets:
    print(f"- ID: {o.get('id')}, Name: {o.get('name')}, City: {o.get('city')}, State: {o.get('state', {}).get('name')}, Address: {o.get('address')}")
