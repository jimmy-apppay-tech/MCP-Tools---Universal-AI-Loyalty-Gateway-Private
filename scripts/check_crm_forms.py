import requests
import json

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274', 'Accept': 'application/json'}

# Check forms
for fid in range(1, 20):
    try:
        r = requests.get(f'https://oasis.api.app360.my/client/form/details/{fid}', headers=headers, timeout=3)
        if r.status_code == 200:
            data = r.json()
            fname = data.get('form', {}).get('name', 'Unknown')
            print(f"=== Form {fid}: {fname} ===")
            cols = data.get('columns', [])
            for c in cols:
                print(f"  Field: {c.get('name')} | Key: {c.get('prefill')} | Editable: {c.get('editable')} | Required: {c.get('required')}")
    except Exception:
        pass
