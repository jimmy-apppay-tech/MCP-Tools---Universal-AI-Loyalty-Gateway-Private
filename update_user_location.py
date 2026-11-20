import requests, re, json
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    t = f.read()
match = re.search(r'headers\s*=\s*({[^}]+})', t)
headers = eval(match.group(1))

wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
for node in wf.get('nodes', []):
    if node.get('name') == 'Extract Dynamic User':
        code = node.get('parameters', {}).get('jsCode', '')
        old_part = "let userText = message.text?.body;\nif (!userText) {\n  if (message.type === 'interactive') {\n    userText = message.interactive?.button_reply?.title || message.interactive?.list_reply?.title || '[Button Clicked]';\n  } else if (message.type === 'image') {\n    userText = '[Image attached]';\n  } else {\n    userText = 'Hello';\n  }\n}"
        new_part = "let userLocation = null;\nif (message.type === 'location' && message.location) {\n  userLocation = {\n    latitude: Number(message.location.latitude),\n    longitude: Number(message.location.longitude),\n    name: message.location.name || '',\n    address: message.location.address || ''\n  };\n}\n\nlet userText = message.text?.body;\nif (!userText) {\n  if (userLocation) {\n    userText = '[Location shared]';\n  } else if (message.type === 'interactive') {\n    userText = message.interactive?.button_reply?.title || message.interactive?.list_reply?.title || '[Button Clicked]';\n  } else if (message.type === 'image') {\n    userText = '[Image attached]';\n  } else {\n    userText = 'Hello';\n  }\n}"
        assert old_part in code, 'old_part not found'
        code = code.replace(old_part, new_part, 1)
        code = code.replace('gatewayUrl: `${gatewayBaseUrl}/api/mcp_runner`', 'userLocation,\n  gatewayUrl: `${gatewayBaseUrl}/api/mcp_runner`')
        node['parameters']['jsCode'] = code
        print('Updated Extract Dynamic User node!')
        break

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Save status:', res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print('Activate status:', act.status_code)
