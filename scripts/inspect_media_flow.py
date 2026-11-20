import requests
import json

headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

for n in wf.get('nodes', []):
    name = n.get('name')
    if any(k in name.lower() for k in ['media', 'send', 'message', 'split', 'bubble', 'format']):
        print(f"=== Node: {name} ===")
        print(f"Type: {n.get('type')}")
        js = n.get('parameters', {}).get('jsCode')
        if js:
            print("jsCode snippet:\n", js[:500])
        else:
            print("Parameters:\n", json.dumps(n.get('parameters'), indent=2)[:500])
