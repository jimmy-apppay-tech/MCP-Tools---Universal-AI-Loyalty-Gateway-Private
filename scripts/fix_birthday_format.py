import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

target_node = None
for n in wf.get('nodes', []):
    if n.get('name') == 'Unified Intent & Registration Classifier':
        target_node = n
        break

if not target_node:
    print("Error: Could not find Unified Intent & Registration Classifier node!")
    exit(1)

code = target_node['parameters']['jsCode']

old_submit = """      registrationData = {
        action: 'register',
        ...reg,
        contact: reg.contact || phone,
        state: rawState,
        state_code: stateCode
      };"""

new_submit = """      // Convert DD/MM/YYYY into YYYY-MM-DD for CRM database compatibility
      let isoBirthday = reg.birthday || '';
      if (isoBirthday && isoBirthday.includes('/')) {
        const parts = isoBirthday.split('/');
        if (parts.length === 3 && parts[2].length === 4) {
          isoBirthday = `${parts[2]}-${parts[1].padStart(2, '0')}-${parts[0].padStart(2, '0')}`;
        }
      }

      registrationData = {
        action: 'register',
        ...reg,
        birthday: isoBirthday,
        contact: reg.contact || phone,
        state: rawState,
        state_code: stateCode
      };"""

if old_submit not in code:
    print("Error: old_submit not found in code!")
else:
    code = code.replace(old_submit, new_submit, 1)
    target_node['parameters']['jsCode'] = code

    clean_payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    r = requests.put(url, headers=headers, json=clean_payload)
    print("PUT status:", r.status_code)
    if r.status_code == 200:
        act = requests.post(f"{url}/activate", headers=headers)
        print("Activate status:", act.status_code)
        print("Successfully updated n8n classifier with ISO Birthday conversion!")
        with open('clf_code_current.js', 'w', encoding='utf-8') as f:
            f.write(code)
