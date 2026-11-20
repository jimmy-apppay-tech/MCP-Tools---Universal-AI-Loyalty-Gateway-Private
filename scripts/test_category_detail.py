import requests

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}

for path in [
    '/client/outlet_category/1',
    '/client/outlet_category/6',
    '/client/outlet_category/8',
    '/client/outlet/details/1',
    '/client/outlet/details/8',
    '/client/outlet_details/1'
]:
    r = requests.get(f'https://oasis.api.app360.my{path}', headers=headers)
    print(path, r.status_code, r.text[:200] if r.status_code == 200 else '')
