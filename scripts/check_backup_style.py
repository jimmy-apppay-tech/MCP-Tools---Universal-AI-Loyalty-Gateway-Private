import json
with open(r'C:\Users\user\Desktop\Work\Work 3 - MCP for Admin Dashboard\workflow_backup_style.json', 'r', encoding='utf-8') as f:
    wf = json.load(f)

for n in wf.get('nodes', []):
    name = n.get('name', '')
    if 'Instant Intent' in name or 'Guest Intent' in name or 'Member Agent' in name or 'Parse Media' in name:
        print(f"=== {name} ===")
        code = n.get('parameters', {}).get('jsCode', '') or str(n.get('parameters', {}))
        for line in code.splitlines():
            if any(k in line.lower() for k in ['welcome', 'points', 'reply', 'fastoutput', 'systemmessage']):
                print(line[:120])
