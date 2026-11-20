import requests

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/executions/157442?includeData=true', headers=headers)
data = resp.json()
rd = data['data']['resultData']['runData']
if 'Parse Media & Message' in rd:
    items = rd['Parse Media & Message'][0]['data']['main'][0]
    print('Parse Media & Message items count:', len(items))
    for idx, it in enumerate(items):
        j = it['json']
        print(f"Item {idx}: has_media={j.get('has_media')}, media_url={j.get('media_url')}, caption={repr(j.get('caption', '')[:40])}")

print('Executed nodes:')
for k in rd.keys():
    print('-', k)
