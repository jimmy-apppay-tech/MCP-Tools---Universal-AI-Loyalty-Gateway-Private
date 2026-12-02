import os
import requests
import json

API_KEY = os.getenv("N8N_API_KEY", "")
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': API_KEY}
wf = requests.get(url, headers=headers).json()

# 1. Update Direct Register CRM Member node to handle both register and submit_ticket
for n in wf['nodes']:
    if n['name'] == 'Direct Register CRM Member':
        # Direct Register node should call gateway for register, or call CRM directly or format params
        print('Found Direct Register CRM Member node:', n['parameters'])
