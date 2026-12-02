import os
import requests
import json

headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
res = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = res.json()

for n in wf.get('nodes', []):
    if n.get('name') in ['Member Agent (WhatsApp)', 'Guest Onboarding Agent (WhatsApp)', 'Member Ollama Model', 'Guest Ollama Model']:
        print(f"=== {n.get('name')} ===")
        print(json.dumps(n.get('parameters', {}), indent=2))
