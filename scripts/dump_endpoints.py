import yaml

with open(r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\config\crm\app360.yaml', 'r', encoding='utf-8') as f:
    data = yaml.safe_load(f)

endpoints = data.get('endpoints', {})
for k, v in endpoints.items():
    print(f"{k}: {v.get('method')} {v.get('path')}")
