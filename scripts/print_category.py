import requests
import json

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}
r = requests.get('https://oasis.api.app360.my/client/outlet_category/1', headers=headers)
print(json.dumps(r.json(), indent=2))

r8 = requests.get('https://oasis.api.app360.my/client/outlet_category/8', headers=headers)
print(json.dumps(r8.json(), indent=2))
