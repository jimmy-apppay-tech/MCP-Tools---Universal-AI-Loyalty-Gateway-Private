import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
r = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=25', headers=headers)
executions = r.json().get('data', [])
for ex in executions:
    # check each execution
    ex_id = ex['id']
    det = requests.get(f'https://n8n.app360.my/api/v1/executions/{ex_id}?includeData=true', headers=headers).json()
    run_data = det.get('data', {}).get('resultData', {}).get('runData', {})
    nodes = list(run_data.keys())
    if 'WhatsApp Webhook' in nodes or 'Extract Dynamic User' in nodes:
        print(f"FOUND WHATSAPP EXECUTION: {ex_id}, status: {ex.get('status')}, started: {ex.get('startedAt')}")
        pm = run_data.get('Parse Media & Message')
        if pm:
            print("  Parse Media output:", json.dumps(pm[0].get('data', {}).get('main', [])[0][0].get('json', {})))
        send_img = run_data.get('Send WhatsApp QR Image')
        if send_img:
            print("  Send WhatsApp QR Image:", json.dumps(send_img[0].get('data', {}).get('main', [])))
        send_reply = run_data.get('Send WhatsApp Reply')
        if send_reply:
            print("  Send WhatsApp Reply:", json.dumps(send_reply[0].get('data', {}).get('main', [])))
        has_qr = run_data.get('Has QR Media?')
        if has_qr:
            print("  Has QR Media branches:", [len(b) for b in has_qr[0].get('data', {}).get('main', [])])
