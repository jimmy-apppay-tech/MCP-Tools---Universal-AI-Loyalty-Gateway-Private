import requests
import json
import re

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
js = clf['parameters']['jsCode']

# Restore edit profile message back to clean clean version as before
old_note = r'\\n\\n_\(Note: To update your protected \*\*Birthday\*\* or \*\*Phone\*\*, please submit a quick request via our official support form \[Form 113\]: \$\{feedbackUrl\}\)_'
replacement = ''

# Check if present
if re.search(old_note, js):
    js = re.sub(old_note, replacement, js, count=1)
    print("Cleaned up note from edit profile!")
else:
    # Let's search directly
    target = r'\n\n_(Note: To update your protected **Birthday** or **Phone**, please submit a quick request via our official support form [Form 113]: ${feedbackUrl})_'
    if target in js:
        js = js.replace(target, '')
        print("Replaced direct target string!")
    else:
        print("Pattern not found, inspecting edit profile block...")

# Remove unused const feedbackUrl in edit profile block
js = js.replace("      const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';\n", "")

clf['parameters']['jsCode'] = js

# Save back to n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Updated n8n status:", res_put.status_code)
