import requests
import json

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=5', headers=headers)
execs = resp.json()['data']
print('Executions:')
for e in execs:
    print(e['id'], e['startedAt'])

target_id = execs[0]['id']
resp_exec = requests.get(f'https://n8n.app360.my/api/v1/executions/{target_id}', headers=headers)
edata = resp_exec.json()
rd = edata['data']['resultData']['runData']
if 'Parse Media & Message' in rd:
    items = rd['Parse Media & Message'][0]['data']['main'][0]
    print(f'Items count: {len(items)}')
    for idx, it in enumerate(items):
        j = it['json']
        print(f"Item {idx}: has_media={j.get('has_media')}, media_url={j.get('media_url')}, caption={repr(j.get('caption', '')[:40])}")

if 'Has QR Media?' in rd:
    h = rd['Has QR Media?'][0]['data']
    print('Has QR Media true output items:', len(h['main'][0]) if len(h['main']) > 0 else 0)
    print('Has QR Media false output items:', len(h['main'][1]) if len(h['main']) > 1 else 0)
