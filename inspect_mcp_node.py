import requests, re, json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for n in wf.get('nodes', []):
    if n.get('name') in ['Format System Error', 'Loyalty MCP Tool', 'Reset Session Handler']:
        print(f"=== Node: {n.get('name')} ===")
        print(json.dumps(n, indent=2))

print("=== Connections to Format System Error ===")
for src, targets in wf.get('connections', {}).items():
    for output_type, conns in targets.items():
        for conn_list in conns:
            for c in conn_list:
                if c.get('node') == 'Format System Error':
                    print(f"From {src} ({output_type}) -> Format System Error")
