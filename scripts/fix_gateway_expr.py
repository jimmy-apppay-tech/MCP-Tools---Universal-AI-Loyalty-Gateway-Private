import json

files = [
    r"C:\Users\user\Downloads\Universal Loyalty AI Agent - Dual Mode (Guest vs Member).json",
    r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\n8n_Universal_Loyalty_Agent.json"
]

target_expr = "={{ $('Extract Dynamic User').item.json.gatewayUrl }}"

for p in files:
    with open(p, "r", encoding="utf-8") as f:
        wf = json.load(f)
    for n in wf["nodes"]:
        if n["name"] in ["Check Member In CRM", "Member MCP Tool", "Guest MCP Tool", "Reset Session Handler"]:
            n["parameters"]["url"] = target_expr
    with open(p, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2, ensure_ascii=False)
    print("Fixed URLs in:", p)
