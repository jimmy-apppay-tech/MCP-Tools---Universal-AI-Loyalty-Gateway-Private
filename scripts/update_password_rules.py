import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# 1. Update password prompt to remove "(at least 6 characters)"
old_prompt = "Almost done! Set a password for your member account (at least 6 characters): 🔒"
new_prompt = "Almost done! Set a password for your member account: 🔒"
js = js.replace(old_prompt, new_prompt)

# 2. Update objection prompt to remove "(minimum 6 characters)"
old_obj = "Please create a password (minimum 6 characters):"
new_obj = "Please enter your password:"
js = js.replace(old_obj, new_obj)

# 3. Remove client-side password length check
old_len_check = """    if (trimmed.length < 6) {
      return { ok: false, err: `Password must be at least 6 characters. Please enter a password: 🔒` };
    }"""
js = js.replace(old_len_check, "    // Password validation delegated to CRM backend")

# 4. Remove all 4-digit PIN references -> password
js = js.replace("Please enter a valid 4-digit numeric PIN (e.g. 1234), or reply *CANCEL* to abort. 🔒", "Please enter your password, or reply *CANCEL* to abort. 🔒")
js = js.replace("✅ *Security PIN set successfully!* 🛡️\n\nYour account is now secured. You will use this 4-digit PIN whenever you redeem vouchers or claim rewards! 😊", "✅ *Password confirmed!* 🛡️\n\nYour account is now secured.")
js = js.replace("Please enter your 4-digit PIN (or reply *CANCEL*): 🔒", "Please enter your password (or reply *CANCEL*): 🔒")
js = js.replace("4-digit security PIN", "password")
js = js.replace("4-digit Security PIN", "password")
js = js.replace("!/^\\d{4}$/.test(cleanPin)", "!cleanPin")

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
