import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/executions?limit=6', headers=headers)
execs = res.json().get('data', [])

for ex in execs:
    eid = ex.get('id')
    r_detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
    det = r_detail.json()
    runData = det.get('data', {}).get('resultData', {}).get('runData', {})
    
    # get user message from webhook or trigger
    webhook = runData.get('WhatsApp Webhook') or runData.get('Webhook')
    user_msg = None
    if webhook:
        try:
            user_msg = webhook[0]['data']['main'][0][0]['json'].get('body', {}).get('entry', [{}])[0].get('changes', [{}])[0].get('value', {}).get('messages', [{}])[0].get('text', {}).get('body')
        except:
            user_msg = str(webhook[0]['data']['main'][0][0]['json'])[:100]
            
    # get final response sent
    final_node = runData.get('Send WhatsApp Reply') or runData.get('Parse Media & Message')
    final_text = None
    if final_node:
        try:
            final_text = final_node[0]['data']['main'][0][0]['json'].get('caption') or final_node[0]['data']['main'][0][0]['json'].get('output')
        except:
            pass
            
    print(f"Exec {eid}: User='{user_msg}' => Final='{final_text}'")
