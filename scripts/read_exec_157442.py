import os
import requests

api_key = os.getenv("N8N_API_KEY", "")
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
