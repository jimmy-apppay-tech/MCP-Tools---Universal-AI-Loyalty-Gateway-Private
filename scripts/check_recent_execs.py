import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/executions?limit=5', headers=headers)
execs = res.json().get('data', [])

for ex in execs:
    eid = ex.get('id')
    created = ex.get('createdAt')
    r_detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
    det = r_detail.json()
    # Check execution data
    runData = det.get('data', {}).get('resultData', {}).get('runData', {})
    print(f"=== Execution {eid} ({created}) ===")
    for node_name, runs in runData.items():
        for run in runs:
            # check output
            data = run.get('data', {})
            txt = json.dumps(data)
            if 'Jimmy Carrick' in txt or '1 active voucher' in txt or 'Welcome back' in txt or 'store locations' in txt:
                print(f"  Node: {node_name}")
                main_out = data.get('main', [[]])[0]
                if main_out:
                    print(f"    Sample: {json.dumps(main_out[0].get('json', {}))[:200]}")
