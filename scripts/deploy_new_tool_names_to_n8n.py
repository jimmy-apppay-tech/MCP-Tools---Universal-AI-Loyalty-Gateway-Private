import json
import requests

path = "C:/Users/user/Downloads/Universal Loyalty AI Agent - v1.1.json"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# Update tool references to the new enterprise standard
replacements = {
    '"manage_member_account"': '"member_manage_account"',
    '"get_member_profile"': '"member_get_profile"',
    '"lookup_outlets"': '"store_list_outlets"',
    '"list_available_vouchers"': '"voucher_list_available"',
    '"manage_voucher_redemption"': '"voucher_claim_or_redeem"',
    '"explore_offers_and_faq"': '"marketing_get_promos_and_faq"',
    '"get_program_rules_and_tiers"': '"loyalty_get_rules_and_tiers"',
    '"get_member_history"': '"member_get_history"',
    '"get_skill_guide"': '"agent_get_skill_guide"'
}

for old_name, new_name in replacements.items():
    text = text.replace(old_name, new_name)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved updated workflow json locally!")

wf = json.loads(text)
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
    print("SUCCESSFULLY DEPLOYED STANDARDIZED MCP TOOL NAMES TO LIVE N8N!")
else:
    print("Update error:", res.text)
