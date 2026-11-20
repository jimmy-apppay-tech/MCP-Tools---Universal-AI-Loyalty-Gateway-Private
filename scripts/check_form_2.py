import requests
import json

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}
r = requests.get('https://oasis.api.app360.my/client/form/details/2', headers=headers)
data = r.json()
print("Form name:", data.get('form', {}).get('name'))
for col in data.get('columns', []):
    print(json.dumps({
        'name': col.get('name'),
        'prefill': col.get('prefill'),
        'editable': col.get('editable'),
        'required': col.get('required')
    }, indent=2))
