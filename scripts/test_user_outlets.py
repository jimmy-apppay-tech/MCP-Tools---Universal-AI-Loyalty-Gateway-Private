import requests

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}
r = requests.get('https://oasis.api.app360.my/client/user/outlets', headers=headers)
print('GET /client/user/outlets:', r.status_code)
print(r.text)
