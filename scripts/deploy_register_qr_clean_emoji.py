import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base_url = 'https://n8n.app360.my/api/v1'
token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {
    'X-N8N-API-KEY': token,
    'User-Agent': 'Mozilla/5.0',
    'Content-Type': 'application/json'
}

# 1. Fetch current workflow
req = urllib.request.Request(f'{base_url}/workflows/qbs6EG2nSNfcB4w2', headers=headers)
with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
    wf = json.loads(res.read().decode('utf-8'))

for node in wf['nodes']:
    name = node.get('name')
    
    # 1. Update Format Register Reply: show member QR pass image and tone down emojis
    if name == 'Format Register Reply':
        node['parameters']['jsCode'] = """// Format Registration Reply & Deliver Member QR Pass
const res = $json || {};
const phone = $('Extract Dynamic User').item?.json?.senderPhone || '';
const base = $('Extract Dynamic User').item?.json?.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const sd = $getWorkflowStaticData('global');
const now = Date.now();

if (res.status === 'success' || res.code === '000') {
  const memberName = res.member_name || res.fullname || 'Member';
  const uid = res.user_id || res.id || '';
  
  // Clean up registration draft state and memory sessions
  if (sd.members) delete sd.members[phone];
  if (sd.sessions) delete sd.sessions[phone];
  if (sd.registrations) delete sd.registrations[phone];

  // Immediately display the generated Member QR pass card
  return {
    output: `[MEDIA_IMAGE: ${base}/api/v2/member_qr/${phone}_${now}.png]\\n*Welcome to Oasis, ${memberName}*\\n\\nYour membership is now active (ID: #${uid}).\\n\\n• Mobile: ${phone}\\n• Status: Active Member\\n\\nHere is your digital member pass to scan at the counter for points and rewards.`
  };
} else {
  console.error('[loyalty-bot] Registration failed:', JSON.stringify(res).slice(0, 500));
  const msg = res.message || 'Registration could not be completed.';
  return {
    output: `Notice: ${msg}\\n\\nPlease reply *Sign up* to try again.`
  };
}"""
        print("Updated Format Register Reply with [MEDIA_IMAGE] member pass and clean tone!")

    # 2. Tone down emojis in Guest Intent Classifier
    elif name == 'Guest Intent Classifier':
        code = node['parameters']['jsCode']
        code = code.replace("Registration cancelled. Feel free to ask about our menu, store locations, or deals anytime! 😊", "Registration cancelled. Feel free to ask about our menu, store locations, or deals anytime.")
        code = code.replace("Linked to *${finalP}*! 👍 What is your *Full Name*? (as per your IC/Passport)", "Linked to *${finalP}*. What is your *Full Name*? (as per your IC/Passport)")
        code = code.replace("Nice to meet you, ${cleanName}! 😊\\n\\nWhat is your *Gender*? (Reply *Male* or *Female*)", "Nice to meet you, ${cleanName}. What is your *Gender*? (Reply *Male* or *Female*)")
        code = code.replace("Got it! What is your *Birthday*? (e.g. *1/7/2000* or *15/05/1998*) 🎂", "Got it. What is your *Birthday*? (e.g. *1/7/2000* or *15/05/1998*)")
        code = code.replace("Just to confirm, is your birthday on *${b.displayDate}*? 🎂\\n\\nReply *YES* to confirm, or *NO* to re-enter.", "Just to confirm, is your birthday on *${b.displayDate}*?\\n\\nReply *YES* to confirm, or *NO* to re-enter.")
        code = code.replace("I couldn't read that date. Please enter your birthday like: *1/7/2000* or *DD/MM/YYYY* 🎂", "I couldn't read that date. Please enter your birthday like: *1/7/2000* or *DD/MM/YYYY*")
        code = code.replace("Saved! 📍 Which *State or Region* are you located in? (e.g. Selangor, KL, Penang, Johor, Perak)", "Saved. Which *State or Region* are you located in? (e.g. Selangor, KL, Penang, Johor, Perak)")
        code = code.replace("No problem! What is your birthday? (e.g. *1/7/2000* or *DD/MM/YYYY*) 🎂", "No problem. What is your birthday? (e.g. *1/7/2000* or *DD/MM/YYYY*)")
        code = code.replace("Great, ${stateName}! 🔒 Please choose a *Password* for your member account.", "Great, ${stateName}. Please choose a *Password* for your member account.")
        code = code.replace("Passwords match! 👍 Do you have a *Referral Code* from a friend?\\n\\nIf not, just reply *NO* or *SKIP* to finish! 🎁", "Passwords match. Do you have a *Referral Code* from a friend?\\n\\nIf not, reply *NO* or *SKIP* to finish.")
        code = code.replace("Awesome! Let's get you registered in under a minute. 😊\\n\\nIs *${phone}* your mobile number? (Reply *YES* to use this number, or *NO* to use another)", "Awesome! Let's get you registered in under a minute.\\n\\nIs *${phone}* your mobile number? (Reply *YES* to use this number, or *NO* to use another)")
        code = code.replace("How can I help you? 😊", "How can I help you?")
        node['parameters']['jsCode'] = code
        print("Toned down emojis across Guest Intent Classifier!")

# 2. Deploy to n8n server
update_payload = {
    "name": wf.get("name"),
    "nodes": wf.get("nodes"),
    "connections": wf.get("connections"),
    "settings": wf.get("settings")
}

put_req = urllib.request.Request(
    f'{base_url}/workflows/qbs6EG2nSNfcB4w2',
    data=json.dumps(update_payload).encode('utf-8'),
    headers=headers,
    method='PUT'
)

with urllib.request.urlopen(put_req, context=ctx, timeout=15) as res:
    res_data = json.loads(res.read().decode('utf-8'))
    print("SUCCESSFULLY DEPLOYED MEMBER QR ON REGISTRATION COMPLETE!")
    print("Workflow updated at:", res_data.get("updatedAt"))

# 3. Sync local file
with open(r'c:\Users\user\Downloads\Universal Loyalty AI Agent - v1.1.json', 'w', encoding='utf-8') as f:
    json.dump(res_data, f, indent=2, ensure_ascii=False)
print("Synced local file: Universal Loyalty AI Agent - v1.1.json")
