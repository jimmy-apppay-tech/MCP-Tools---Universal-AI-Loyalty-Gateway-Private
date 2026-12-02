import os
import requests

headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
res = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=25', headers=headers).json()

for e in res.get('data', []):
    eid = e.get('id')
    detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in runData:
        userText = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json'].get('userText')
        print(f"Exec {eid}: userText='{userText}'")
        if 'Send WhatsApp QR Image' in runData:
            print(" -> Sent via Send WhatsApp QR Image!")
        if 'Send WhatsApp Reply' in runData:
            print(" -> Sent via Send WhatsApp Reply!")
        if 'Has QR Media?' in runData:
            out_cond = runData['Has QR Media?'][0]['data']
            print(" -> Has QR Media branches:", list(out_cond.keys()))
