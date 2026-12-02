import os
import requests
import json

token = os.getenv("N8N_API_KEY", "")
headers = {'X-N8N-API-KEY': token}
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

nodes_referencing = []
for n in wf.get('nodes', []):
    s = n.get('parameters', {}).get('jsCode', '')
    if "$('" in s:
        for line in s.splitlines():
            if "$('" in line:
                nodes_referencing.append((n['name'], line.strip()))

for name, line in nodes_referencing:
    print(f"[{name}] -> {line}")
