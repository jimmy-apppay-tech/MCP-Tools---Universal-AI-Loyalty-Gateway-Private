import requests, re

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

for eid in ['156368', '156369', '156370', '156371', '156372', '156373', '156374', '156375']:
    detail = requests.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers).json()
    runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
    if 'Extract Dynamic User' in runData:
        user_node = runData['Extract Dynamic User'][0]['data']['main'][0][0]['json']
        print(f"Exec {eid}: userText = {user_node.get('userText')}")
    else:
        print(f"Exec {eid}: keys = {list(runData.keys())}")
