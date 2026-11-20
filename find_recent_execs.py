import requests

API_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
url = 'https://n8n.app360.my/api/v1/executions?limit=30'
headers = {'X-N8N-API-KEY': API_KEY}

execs = requests.get(url, headers=headers).json()
for e in execs.get('data', []):
    eid = e['id']
    det = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    keys = list(det['data']['resultData']['runData'].keys())
    if 'Extract Dynamic User' in keys:
        u_msg = det['data']['resultData']['runData']['Extract Dynamic User'][0]['data']['main'][0][0]['json'].get('userMessage')
        print(f'Exec {eid}: userMessage="{u_msg}"')
        if 'Unified Intent & Registration Classifier' in keys:
            clf = det['data']['resultData']['runData']['Unified Intent & Registration Classifier'][0]['data']['main'][0][0]['json']
            print(f'   clf isFastPath={clf.get("isFastPath")}, isInteractiveMenu={clf.get("isInteractiveMenu")}')
            print(f'   clf output: {repr(clf.get("output")[:80]) if clf.get("output") else None}')
