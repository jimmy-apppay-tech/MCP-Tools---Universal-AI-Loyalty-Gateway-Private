import requests
import subprocess

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

for node_name in ['Parse Media & Message', 'Unified Intent & Registration Classifier', 'Extract Dynamic User']:
    n = next(node for node in wf['nodes'] if node['name'] == node_name)
    js = n['parameters']['jsCode']
    sub_code = '(function(){\n' + js + '\n})'
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/scripts/tmp_check.js', 'w', encoding='utf-8') as tf:
        tf.write(sub_code)
    res = subprocess.run(['node', '--check', 'c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/scripts/tmp_check.js'], capture_output=True, text=True)
    print(f'Node "{node_name}": status = {"VALID (0)" if res.returncode == 0 else "ERROR"}')
    if res.returncode != 0:
        print(res.stderr)
