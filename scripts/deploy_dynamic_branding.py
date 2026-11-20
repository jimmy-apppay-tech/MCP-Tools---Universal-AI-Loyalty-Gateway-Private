import json
import requests

path = "C:/Users/user/Downloads/Universal Loyalty AI Agent - v1.1.json"
with open(path, "r", encoding="utf-8") as f:
    wf = json.load(f)

for node in wf["nodes"]:
    if node["name"] == "Format Register Reply":
        code = node["parameters"]["jsCode"]
        code = code.replace("*Welcome to Oasis, ${memberName}*", "*Welcome to ${brandName}, ${memberName}*")
        code = code.replace(
            "const base = $('Extract Dynamic User').item?.json?.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';",
            "const base = $('Extract Dynamic User').item?.json?.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';\nconst brandName = $('Check Member In CRM').item?.json?.brand_name || 'Our Program';"
        )
        node["parameters"]["jsCode"] = code
        print("Updated Format Register Reply!")

    elif node["name"] == "Instant Intent Classifier":
        code = node["parameters"]["jsCode"]
        code = code.replace("Welcome back to Oasis.", "Welcome back to ${brandName}.")
        code = code.replace(
            "const memberData = memberDataRaw?.status === 'already_registered' ? memberDataRaw : null;",
            "const memberData = memberDataRaw?.status === 'already_registered' ? memberDataRaw : null;\nconst brandName = memberDataRaw?.brand_name || 'our loyalty program';"
        )
        node["parameters"]["jsCode"] = code
        print("Updated Instant Intent Classifier!")

    elif node["name"] == "Parse Media & Message":
        code = node["parameters"]["jsCode"]
        code = code.replace("Welcome back to Oasis.", "Welcome back to ${brandName}.")
        code = code.replace("Welcome to Oasis 👋", "Welcome to ${brandName} 👋")
        code = code.replace(
            "const message = entry?.messages?.[0] || $json.messages?.[0];",
            "const message = entry?.messages?.[0] || $json.messages?.[0];\nconst brandName = $('Check Member In CRM').item?.json?.brand_name || 'our store';"
        )
        node["parameters"]["jsCode"] = code
        print("Updated Parse Media & Message!")

with open(path, "w", encoding="utf-8") as f:
    json.dump(wf, f, indent=2)

print("Saved workflow json locally!")

# Push to live n8n
N8N_URL = "https://n8n.app360.my"
N8N_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {"X-N8N-API-KEY": N8N_KEY}

update_payload = {
    "name": wf["name"],
    "nodes": wf["nodes"],
    "connections": wf["connections"],
    "settings": wf.get("settings", {})
}

res = requests.put(f"{N8N_URL}/api/v1/workflows/qbs6EG2nSNfcB4w2", json=update_payload, headers=headers)
print("n8n update status:", res.status_code)
if res.status_code == 200:
    print("SUCCESSFULLY DEPLOYED DYNAMIC BRANDING TO N8N!")
else:
    print("Update error:", res.text)
