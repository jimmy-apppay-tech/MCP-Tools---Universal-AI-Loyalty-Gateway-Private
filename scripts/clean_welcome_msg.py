import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

target_node = None
for n in wf.get('nodes', []):
    if n.get('name') == 'Parse Media & Message':
        target_node = n
        break

if not target_node:
    print("Error: Could not find Parse Media & Message node!")
    exit(1)

code = target_node['parameters']['jsCode']

# Find the successMsg block
old_msg_block = """    const successMsg = `🎉 *Welcome to ${brandName}, ${memberName}!*

Your membership account is now active! ✨` +
      (memberId ? `\\n🆔 *Member ID*: #${memberId}` : '') +
      `\\n📱 *Registered Phone*: +${registeredContact}` +
      `\\n💰 *Welcome Bonus*: 100 Points credited` +
      `\\n🎟️ *Vouchers*: 1x Welcome Voucher added to your wallet\\n\\n` +
      `Here is your **Digital Member QR Badge**! Show this at our counter to collect points and enjoy member privileges. 💳\\n\\n` +
      `Type *Points* or *Menu* anytime to view your rewards! 😊`;"""

clean_short_msg_block = """    const successMsg = `🎉 *Welcome to ${brandName}, ${memberName}!*

Your membership account is now active! ✨` +
      (memberId ? `\\n🆔 *Member ID*: #${memberId}` : '') +
      `\\n📱 *Registered Phone*: +${registeredContact}\\n\\n` +
      `Show this member card at our counter to start earning points and enjoy member rewards! 💳\\n\\n` +
      `Type *Points* or *Menu* anytime to view your rewards. 😊`;"""

if old_msg_block not in code:
    print("Warning: old_msg_block exact match not found. Trying regex or line replace...")
    idx_start = code.find("const successMsg = `🎉 *Welcome to ${brandName}, ${memberName}!*")
    idx_end = code.find("return {", idx_start)
    if idx_start != -1 and idx_end != -1:
        code = code[:idx_start] + clean_short_msg_block + "\n\n    " + code[idx_end:]
        print("Replaced via index boundaries!")
    else:
        print("Error: Could not find successMsg bounds!")
        exit(1)
else:
    code = code.replace(old_msg_block, clean_short_msg_block, 1)
    print("Replaced via exact block match!")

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
    print("Successfully cleaned welcome message (removed 100 points & fake voucher claims)!")
    with open('parse_media_code.js', 'w', encoding='utf-8') as f:
        f.write(code)
