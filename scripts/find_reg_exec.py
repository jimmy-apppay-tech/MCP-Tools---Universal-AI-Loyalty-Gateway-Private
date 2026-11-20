import requests

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=50', headers=headers)
for e in resp.json()['data']:
    eid = e['id']
    resp_e = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
    rd = resp_e.json().get('data', {}).get('resultData', {}).get('runData', {})
    if 'Direct Register CRM Member' in rd:
        print(f"Found Direct Register in execution {eid} at {e['startedAt']}!")
        res_reg = rd['Direct Register CRM Member'][0]['data']['main'][0][0]['json']
        print(res_reg)
        break
