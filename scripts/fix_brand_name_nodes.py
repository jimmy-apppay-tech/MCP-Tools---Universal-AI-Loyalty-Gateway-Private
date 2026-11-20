import json
import requests

path = "C:/Users/user/Downloads/Universal Loyalty AI Agent - v1.1.json"
with open(path, "r", encoding="utf-8") as f:
    wf = json.load(f)

for node in wf["nodes"]:
    name = node["name"]
    code = node.get("parameters", {}).get("jsCode", "")
    
    if name == "Guest Intent Classifier":
        # Inject brandName at top after const ext
        if "const brandName" not in code:
            code = code.replace(
                "const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};",
                "const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};\nconst brandName = $('Check Member In CRM').item?.json?.brand_name || 'our store';"
            )
            node["parameters"]["jsCode"] = code
            print("Fixed Guest Intent Classifier: added const brandName!")

    elif name == "Instant Intent Classifier":
        if "const brandName" not in code:
            code = code.replace(
                "const memberData = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};",
                "const memberData = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};\nconst brandName = memberData.brand_name || 'our store';"
            )
            node["parameters"]["jsCode"] = code
            print("Fixed Instant Intent Classifier: added const brandName!")

    elif name == "Parse Media & Message":
        if "const brandName" not in code:
            code = code.replace(
                "const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};",
                "const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};\nconst brandName = $('Check Member In CRM').item?.json?.brand_name || 'our store';"
            )
            node["parameters"]["jsCode"] = code
            print("Fixed Parse Media & Message: added const brandName!")

with open(path, "w", encoding="utf-8") as f:
    json.dump(wf, f, indent=2)

print("Saved fixed workflow locally!")

# Push to live n8n
N8N_URL = "https://n8n.app360.my"
N8N_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ"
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
    print("SUCCESSFULLY DEPLOYED FIX TO N8N!")
else:
    print("Update error:", res.text)
