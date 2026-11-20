import requests, re
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    t = f.read()
match = re.search(r'headers\s*=\s*({[^}]+})', t)
headers = eval(match.group(1))

r = requests.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=50', headers=headers)
execs = r.json().get('data', [])
for ex in execs:
    eid = ex.get('id')
    r_ex = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
    d = r_ex.json().get('data', {})
    ext = d.get('resultData', {}).get('runData', {}).get('Extract Dynamic User', [])
    if ext:
        txt = ext[0].get('data', {}).get('main', [[]])[0][0].get('json', {}).get('userText', '')
        if any(w in txt.lower() for w in ['use', 'voucher', 'now', 'redeem']):
            print(f"Match in Exec {eid} at {ex.get('startedAt')}: userText={repr(txt)}")
