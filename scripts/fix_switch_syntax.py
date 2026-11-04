import json

files = [
    r"C:\Users\user\Downloads\Universal Loyalty AI Agent - Dual Mode (Guest vs Member).json",
    r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\n8n_Universal_Loyalty_Agent.json"
]

for p in files:
    with open(p, "r", encoding="utf-8") as f:
        content = f.read()
    content = content.replace("{{ .status }}", "{{ $json.status }}")
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    print("Cleaned:", p)
