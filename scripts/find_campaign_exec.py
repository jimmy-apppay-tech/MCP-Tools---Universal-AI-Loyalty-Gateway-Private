import requests

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=50', headers=headers)
for e in resp.json()['data']:
    eid = e['id']
    resp_e = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
    rd = resp_e.json().get('data', {}).get('resultData', {}).get('runData', {})
    if 'Parse Media & Message' in rd:
        items = rd['Parse Media & Message'][0]['data']['main'][0]
        # Check if any item has campaign
        texts = [it['json'].get('caption', '') + it['json'].get('text', '') for it in items]
        if any('campaign' in t.lower() or 'big sale' in t.lower() for t in texts):
            print(f'FOUND CAMPAIGN EXECUTION: {eid} at {e["startedAt"]}')
            for idx, it in enumerate(items):
                j = it['json']
                print(f"  Item {idx}: has_media={j.get('has_media')}, media_url={j.get('media_url')}, caption={repr(j.get('caption', '')[:40])}")
            if 'Has QR Media?' in rd:
                hq = rd['Has QR Media?'][0]['data']['main']
                print(f"  Has QR Media: True branch={len(hq[0]) if len(hq) > 0 else 0}, False branch={len(hq[1]) if len(hq) > 1 else 0}")
            if 'Send WhatsApp QR Image' in rd:
                print("  Send WhatsApp QR Image executed!")
            if 'Loop Over Bubbles' in rd:
                print("  Loop Over Bubbles executed!")
            break
