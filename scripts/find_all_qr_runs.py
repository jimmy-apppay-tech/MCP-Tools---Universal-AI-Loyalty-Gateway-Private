import requests

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=35', headers=headers).json()

for e in res.get('data', []):
    eid = e.get('id')
    detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in runData:
        userText = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json'].get('userText')
        if 'qr' in userText.lower():
            started = e.get('startedAt')
            classifier_step = runData.get('Instant Intent Classifier', [{}])[0].get('data', {}).get('main', [[{}]])[0][0].get('json', {})
            classifier_out = classifier_step.get('output')
            print(f"Exec {eid} ({started}): userText='{userText}'")
            print("  Classifier output:", repr(classifier_out))
            if 'Parse Media & Message' in runData:
                pm_out = runData['Parse Media & Message'][0]['data']['main'][0][0]['json']
                print("  Parse Media output: has_media =", pm_out.get('has_media'), ", media_url =", pm_out.get('media_url'))
            if 'Send WhatsApp QR Image' in runData:
                print("  => SENT TO Send WhatsApp QR Image!")
            if 'Send WhatsApp Reply' in runData:
                print("  => SENT TO Send WhatsApp Reply!")
