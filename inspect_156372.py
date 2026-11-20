import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

detail = requests.get('https://n8n.app360.my/api/v1/executions/156372?includeData=true', headers=headers).json()
runData = detail.get('data', {}).get('resultData', {}).get('runData', {})
for k, v in runData.items():
    try:
        out = v[0]['data']['main'][0][0]['json']
        print(f'Node [{k}]: keys = {list(out.keys())[:5]}')
        if 'chatInput' in out or 'userMessage' in out or 'text' in out or 'body' in out:
            print(f'   detail: chatInput={out.get("chatInput")}, userMsg={out.get("userMessage")}, text={out.get("text")}')
    except Exception as e:
        print(f'Node [{k}]: error {e}')
