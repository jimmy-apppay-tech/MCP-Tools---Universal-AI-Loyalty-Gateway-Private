import os
import requests

headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
res = requests.get('https://n8n.app360.my/api/v1/executions/155186?includeData=true', headers=headers).json()
runData = res.get('data', {}).get('resultData', {}).get('runData', {})
pm_run = runData.get('Parse Media & Message')[0]
print("executionStatus:", pm_run.get('executionStatus'))
print("error:", pm_run.get('error'))
print("hints:", pm_run.get('hints'))
