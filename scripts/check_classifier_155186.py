import os
import requests
import json

headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
res = requests.get('https://n8n.app360.my/api/v1/executions/155186?includeData=true', headers=headers).json()
runData = res.get('data', {}).get('resultData', {}).get('runData', {})

print('=== Instant Intent Classifier Output in #155186 ===')
print(json.dumps(runData.get('Instant Intent Classifier'), indent=2))
