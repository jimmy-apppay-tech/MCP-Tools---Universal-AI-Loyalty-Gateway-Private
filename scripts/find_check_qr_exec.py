import requests

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=15', headers=headers).json()
for e in res['data']:
    eid = e['id']
    det = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    rd = det.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in rd:
        userText = rd['Extract Dynamic User'][0]['data']['main'][0][0]['json'].get('userText')
        print(f"Exec {eid}: userText='{userText}'")
        if 'Parse Media & Message' in rd:
            pm = rd['Parse Media & Message'][0]['data']['main'][0][0]['json']
            print(f"  has_media: {pm.get('has_media')}, media_url: {pm.get('media_url')}")
        if 'Instant Intent Classifier' in rd:
            cl = rd['Instant Intent Classifier'][0]['data']['main'][0][0]['json']
            print(f"  classifier output snippet: {repr(cl.get('output'))[:80]}")
        break
