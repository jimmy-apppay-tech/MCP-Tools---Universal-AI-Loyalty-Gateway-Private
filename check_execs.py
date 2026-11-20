import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

for eid in ['156375', '156372', '156371']:
    detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in runData:
        user_node = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json']
        print(f"Exec {eid}: userText = {repr(user_node.get('userText'))}")
    if 'Unified Intent & Registration Classifier' in runData:
        clf = runData['Unified Intent & Registration Classifier'][0]['data']['main'][0][0]['json']
        txt = clf.get('fastOutput') or clf.get('text')
        print(f"   output = {repr(txt)[:80]}...")
