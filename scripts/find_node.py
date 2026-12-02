import os
import requests
import json

headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
res = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = res.json()

print(f"Total nodes: {len(wf.get('nodes', []))}")
for node in wf.get('nodes', []):
    content = json.dumps(node)
    for needle in ['worth RM', 'active voucher', 'Reply "QR"', 'Welcome back to Oasis', 'store locations']:
        if needle.lower() in content.lower():
            print(f"Matched '{needle}' in Node: '{node.get('name')}' (Type: {node.get('type')})")
