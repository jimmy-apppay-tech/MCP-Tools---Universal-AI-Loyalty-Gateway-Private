import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

connections = wf.get('connections', {})
for src, tgts in connections.items():
    if 'Parse Media & Message' in src or 'Check Custom Phone Available?' in src:
        print(f"{src} -> {tgts}")
    for t_type, t_list in tgts.items():
        for t_item in t_list:
            for t_node in t_item:
                target_name = t_node.get('node')
                if target_name in ('Parse Media & Message', 'Check Custom Phone Available?'):
                    print(f"{src} feeds into -> {target_name}")
