import requests, re

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

for eid in range(156360, 156376):
    try:
        detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
        runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
        if 'Extract Dynamic User' in runData:
            user_node = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json']
            u_text = user_node.get('userText')
            sender = user_node.get('senderPhone')
            clf = runData.get('Unified Intent & Registration Classifier', [{}])[0].get('data', {}).get('main', [[]])[0][0].get('json', {})
            txt = clf.get('fastOutput') or clf.get('text')
            print(f'Exec {eid} ({sender}): "{u_text}" -> {repr(txt)[:60]}')
    except Exception as e:
        pass
