import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        code = n['parameters']['jsCode']
        break

# 1. Update isEditProfile to recognize interactiveId === 'menu_edit_profile'
code = code.replace(
    "const isEditProfile = isMember && (",
    "const isEditProfile = isMember && (\n  interactiveId === 'menu_edit_profile' ||"
)

# 2. Add 'Edit Profile' to Member Interactive Menu under STORES & SUPPORT
old_menu_section = '''              {
                title: 'STORES & SUPPORT',
                rows: [
                  { id: 'menu_outlets', title: 'Find Outlets', description: 'Operating hours & addresses' },
                  { id: 'menu_support', title: 'Customer Feedback', description: 'Submit feedback & customer care' }
                ]
              }'''

new_menu_section = '''              {
                title: 'STORES & SUPPORT',
                rows: [
                  { id: 'menu_outlets', title: 'Find Outlets', description: 'Operating hours & addresses' },
                  { id: 'menu_edit_profile', title: 'Edit Profile', description: 'Update name, state, password' },
                  { id: 'menu_support', title: 'Customer Feedback', description: 'Submit feedback & customer care' }
                ]
              }'''

assert old_menu_section in code, "old_menu_section not found"
code = code.replace(old_menu_section, new_menu_section, 1)

for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        n['parameters']['jsCode'] = code

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put(url, headers=headers, json=payload)
print('Added Edit Profile to WhatsApp interactive menu, status:', res.status_code)
