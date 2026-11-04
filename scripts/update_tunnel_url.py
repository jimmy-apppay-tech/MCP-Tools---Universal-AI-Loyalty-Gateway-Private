import json, re

new_base = "https://resistance-bureau-newark-lift.trycloudflare.com"

files = [
    r"C:\Users\user\Downloads\Universal Loyalty AI Agent - Dual Mode (Guest vs Member).json",
    r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\n8n_Universal_Loyalty_Agent.json"
]

for p in files:
    with open(p, "r", encoding="utf-8") as f:
        wf = json.load(f)
    for n in wf["nodes"]:
        if n["name"] == "Extract Dynamic User":
            code = n["parameters"]["jsCode"]
            code = re.sub(r"const gatewayBaseUrl = [\'\"].*?[\'\"];", f"const gatewayBaseUrl = '{new_base}';", code)
            n["parameters"]["jsCode"] = code
        # Also clean any mock example phone in Member MCP Tool description
        if n["name"] == "Member MCP Tool":
            json_body = n["parameters"].get("jsonBody", "")
            json_body = json_body.replace("601130516004", "601XXXXXXXX")
            n["parameters"]["jsonBody"] = json_body
    with open(p, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2, ensure_ascii=False)
    print("Updated:", p)
