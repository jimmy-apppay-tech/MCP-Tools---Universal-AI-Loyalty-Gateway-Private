import requests

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}
r = requests.get('https://oasis.api.app360.my/client/outlets', headers=headers)
print('GET /client/outlets:', r.status_code)
print(r.text)

r2 = requests.get('https://oasis.api.app360.my/client/outlet_categories', headers=headers)
print('GET /client/outlet_categories:', r2.status_code)
print(r2.text)
