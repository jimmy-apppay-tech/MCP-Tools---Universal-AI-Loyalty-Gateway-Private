import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

prompts_found = []
for n in wf.get('nodes', []):
    node_name = n.get('name', '')
    node_type = n.get('type', '')
    params = n.get('parameters', {})
    
    # Check options.systemMessage or text or systemPrompt
    for k, v in params.items():
        if isinstance(v, str) and len(v) > 50:
            prompts_found.append((node_name, node_type, k, v))
        elif isinstance(v, dict):
            for sub_k, sub_v in v.items():
                if isinstance(sub_v, str) and len(sub_v) > 50:
                    prompts_found.append((node_name, node_type, f"{k}.{sub_k}", sub_v))

print(f"Total prompt fields found: {len(prompts_found)}")
for node_name, node_type, param_name, text in prompts_found:
    print(f"[{node_name}] ({node_type}) -> param '{param_name}': {len(text)} chars (~{len(text)//4} tokens)")
    if 'Agent' in node_name or 'system' in param_name.lower():
        with open(f"prompt_{node_name.replace(' ', '_')}.txt", "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Saved to prompt_{node_name.replace(' ', '_')}.txt")
