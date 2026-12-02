import os
import requests
import json

n8n_key = os.getenv("N8N_API_KEY", "")
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=25', headers=headers)
for e in r.json().get('data', []):
    eid = e.get('id')
    detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in runData:
        items = runData['Extract Dynamic User'][0]['data']['main'][0]
        if items:
            u = items[0]['json']
            txt = u.get('userText')
            print(f"Exec {eid}: userText = '{txt}'")
            if 'Unified Intent & Registration Classifier' in runData:
                c = runData['Unified Intent & Registration Classifier'][0]['data']['main'][0][0]['json']
                print(f"       -> isFastPath: {c.get('isFastPath')}, fastOutput: {c.get('fastOutput')[:60] if c.get('fastOutput') else None}")
