import requests

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

for eid in range(156705, 156716):
    try:
        r = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
        runData = r.get('data', {}).get('resultData', {}).get('runData', {})
        if 'Extract Dynamic User' in runData:
            ext = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json']
            msg = ext.get('userText')
            print(f'Exec {eid}: userText = {msg}')
            if 'Loyalty Concierge Agent' in runData:
                agent = runData['Loyalty Concierge Agent'][0]['data']['main'][0][0]['json']
                print(f'   Agent: {agent.get("output")[:60]}')
            if 'Parse Media & Message' in runData:
                pm = runData['Parse Media & Message'][0]['data']['main'][0][0]['json']
                print(f'   media_url: {pm.get("media_url")}')
    except Exception as e:
        print(f'Err {eid}: {e}')
