import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

r = requests.get('https://n8n.app360.my/api/v1/executions?limit=15', headers=headers)
for e in r.json().get('data', []):
    eid = e['id']
    detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in runData:
        user_out = runData['Extract Dynamic User'][0].get('data', {}).get('main', [[]])[0][0].get('json', {})
        txt = user_out.get('userText')
        sender = user_out.get('senderPhone')
        print(f"=== Execution {eid} | Sender: {sender} | Text: '{txt}' ===")
        print(f"Nodes executed: {list(runData.keys())}")
        if 'Direct Register CRM Member' in runData:
            print("Direct Register CRM Member output:", runData['Direct Register CRM Member'][0].get('data', {}).get('main', [[]])[0])
        if 'Unified Intent & Registration Classifier' in runData:
            clf_out = runData['Unified Intent & Registration Classifier'][0].get('data', {}).get('main', [[]])[0][0].get('json', {})
            print("Classifier Out:", {
                'is_fast_path': clf_out.get('is_fast_path'),
                'fastOutput': clf_out.get('fastOutput'),
                'isRegistrationSubmission': clf_out.get('isRegistrationSubmission'),
                'registrationData': clf_out.get('registrationData')
            })
        print()
