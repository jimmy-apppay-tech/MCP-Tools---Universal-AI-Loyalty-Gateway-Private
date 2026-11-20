import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
r_det = requests.get('https://n8n.app360.my/api/v1/executions/155055?includeData=true', headers=headers).json()
runData = r_det.get('data', {}).get('resultData', {}).get('runData', {})

print("=== EXEC 155055 ===")
tool_data = runData.get('Member MCP Tool', [])
for run in tool_data:
    print("Tool run:")
    print(json.dumps(run.get('data', {}), indent=2))
