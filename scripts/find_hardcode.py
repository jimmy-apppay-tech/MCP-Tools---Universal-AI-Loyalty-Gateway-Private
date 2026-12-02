import os
import requests
import json

headers = {
    'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")
}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

print("Checking nodes with hardcoded PFCC / Puchong:")
for n in wf.get('nodes', []):
    name = n.get('name')
    txt = json.dumps(n).lower()
    if 'pfcc' in txt or 'puchong' in txt:
        print(f" -> Node: {name}")
