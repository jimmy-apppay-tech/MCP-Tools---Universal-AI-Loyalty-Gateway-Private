import os
import json
import requests

path = "C:/Users/user/Downloads/Universal Loyalty AI Agent - v1.1.json"
with open(path, "r", encoding="utf-8") as f:
    wf = json.load(f)

for node in wf["nodes"]:
    if node["name"] == "Guest Intent Classifier":
        code = node["parameters"]["jsCode"]
        code = code.replace(
            "fastOutput = `Great! What is your *Full Name*? (as per your IC/Passport)`;",
            "fastOutput = `Great! What is your *Full Name*?`;"
        )
        code = code.replace(
            "fastOutput = `Linked to *${finalP}*. What is your *Full Name*? (as per your IC/Passport)`;",
            "fastOutput = `Linked to *${finalP}*. What is your *Full Name*?`;"
        )
        node["parameters"]["jsCode"] = code
        print("Removed (as per your IC/Passport) from Guest Intent Classifier!")

with open(path, "w", encoding="utf-8") as f:
    json.dump(wf, f, indent=2)

print("Saved workflow json locally!")

# Push to live n8n
N8N_URL = "https://n8n.app360.my"
N8N_KEY = os.getenv("N8N_API_KEY", "")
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
    print("SUCCESSFULLY DEPLOYED CLEAN FULL NAME PROMPT TO N8N!")
else:
    print("Update error:", res.text)
