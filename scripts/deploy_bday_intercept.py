import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

# Locate classifier node
target_node = None
for n in wf.get('nodes', []):
    if n.get('name') == 'Unified Intent & Registration Classifier':
        target_node = n
        break

if not target_node:
    print("Error: Could not find Unified Intent & Registration Classifier node!")
    exit(1)

code = target_node['parameters']['jsCode']

old_block = """  if (key === 'birthday' || field.type === 'date') {
    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }"""

new_block = """  if (key === 'birthday' || field.type === 'date') {
    // Smart FAQ & Objection Intercept (e.g. "Why need my birthday?", "Kenapa nak birthday?", "Why?")
    const isBirthdayQuestionOrObjection = /[?]/i.test(trimmed) ||
      /^(?:why|how|what|kenapa|mengapa|apa|sebab|pasal|for\s*what)\b/i.test(trimmed) ||
      /(?:need|collect|ask|simpan|minta|nak|guna|use)\s+(?:my|the|for)?\s*(?:birthday|birthdate|dob|tarikh\s*lahir|bday)/i.test(trimmed);

    if (isBirthdayQuestionOrObjection) {
      return {
        ok: false,
        err: `We ask for your birthday so Oasis can automatically credit your *free birthday treats & vouchers* during your birthday month! 🎂🎁✨\\n\\n_(We only use this to send you rewards and never share your details)._\\n\\nTo receive your birthday rewards, just reply with your birth date (e.g. *20/02/1998*):`
      };
    }

    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }"""

if old_block not in code:
    print("Error: old_block not found in code. Normalizing whitespace...")
    # Try with unix line endings or looser match
    idx = code.find("const validDob = parseAndValidateBirthday(trimmed);")
    if idx != -1:
        print("Found line near index", idx)
else:
    code = code.replace(old_block, new_block, 1)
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
        print("Successfully updated live n8n workflow with Birthday Question Intercept!")
