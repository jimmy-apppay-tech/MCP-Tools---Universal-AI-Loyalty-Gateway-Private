import os
import requests

headers = {
    'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")
}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

for n in wf.get('nodes', []):
    if n.get('name') == 'Member Agent (WhatsApp)':
        print('=== Member Agent System Message ===')
        print(n.get('parameters', {}).get('options', {}).get('systemMessage'))
