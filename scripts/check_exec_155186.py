import os
import requests
import json

headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
res = requests.get('https://n8n.app360.my/api/v1/executions/155186?includeData=true', headers=headers).json()
runData = res.get('data', {}).get('resultData', {}).get('runData', {})

print('=== Parse Media & Message Output in #155186 ===')
print(json.dumps(runData.get('Parse Media & Message'), indent=2))

print('=== Has QR Media? Output in #155186 ===')
print(json.dumps(runData.get('Has QR Media?'), indent=2))
