import json
import requests

wf_path = "C:/Users/user/Downloads/Universal Loyalty AI Agent - v1.1.json"
js_path = "C:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/scripts/schema_driven_classifier.js"

with open(wf_path, "r", encoding="utf-8") as f:
    wf = json.load(f)

with open(js_path, "r", encoding="utf-8") as f:
    schema_js = f.read()

for node in wf["nodes"]:
    if node["name"] == "Guest Intent Classifier":
        node["parameters"]["jsCode"] = schema_js
        print("Updated Guest Intent Classifier with 100% Schema-Driven Form Loop!")

with open(wf_path, "w", encoding="utf-8") as f:
    json.dump(wf, f, indent=2)

print("Saved workflow json locally!")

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
    print("SUCCESSFULLY DEPLOYED 100% SCHEMA-DRIVEN REGISTRATION ENGINE TO LIVE N8N!")
else:
    print("Update error:", res.text)
