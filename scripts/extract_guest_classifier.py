import requests
import os

headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

save_dir = r'C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\scripts'
for n in wf.get('nodes', []):
    if n.get('name') == 'Guest Intent Classifier':
        with open(os.path.join(save_dir, 'current_guest_classifier_workflow.js'), 'w', encoding='utf-8') as f:
            f.write(n.get('parameters', {}).get('jsCode', ''))
        print('Saved Guest Intent Classifier code.')
