import requests

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

for eid in range(156685, 156696):
    try:
        r = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
        runData = r.get('data', {}).get('resultData', {}).get('runData', {})
        if 'Extract Dynamic User' in runData:
            ext = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json']
            msg = ext.get('userText')
            agent = runData.get('Loyalty Concierge Agent', [{}])[0].get('data', {}).get('main', [[]])[0]
            out = agent[0].get('json', {}).get('output') if agent else None
            print(f'Exec {eid}: msg = "{msg}", out = "{out[:60] if out else None}"')
    except Exception as e:
        print(f'Exec {eid} err: {e}')
