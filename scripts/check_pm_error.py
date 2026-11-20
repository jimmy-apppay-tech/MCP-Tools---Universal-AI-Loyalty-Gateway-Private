import requests

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/executions/155186?includeData=true', headers=headers).json()
runData = res.get('data', {}).get('resultData', {}).get('runData', {})
pm_run = runData.get('Parse Media & Message')[0]
print("executionStatus:", pm_run.get('executionStatus'))
print("error:", pm_run.get('error'))
print("hints:", pm_run.get('hints'))
