import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()

# 1. Update Format Reset Reply
for n in wf['nodes']:
    if n['name'] == 'Format Reset Reply':
        n['parameters']['assignments']['assignments'][0]['value'] = "🔄 Your chat session and form have been reset. How can I help you today? 😊"
        print("Updated Format Reset Reply text!")

# 2. Update Check Reset Command node condition to include all reset variants
reset_node = next(n for n in wf['nodes'] if n['name'] == 'Check Reset Command')
reset_cond = reset_node['parameters']['conditions']['conditions'][0]
reset_cond['leftValue'] = "={{ ['RESET', 'CLEAR', 'RESTART', 'RELOAD', 'SEMULA', 'KELUAR', '/RESET', 'RESET GUEST'].includes(String($json.userText ?? '').trim().toUpperCase()) }}"
print("Updated Check Reset Command conditions!")

# 3. Update Unified Intent & Registration Classifier to add MENU/HELP and CANCEL
clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# Add isHelp and isCancel intent detection
intent_needle = "const isGreeting = (words <= 2) && ("
intent_add = """const isHelp = (words <= 3) && (
  /^(?:menu|help|commands|bantuan|tolong|panduan|bantuan|菜单|帮助)$/i.test(rawNorm) ||
  hasWord('menu', 'help', 'commands', 'command')
);

const isCancelCommand = (words <= 3) && (
  /^(?:cancel|batal|stop|quit|exit|tak\\s*nak|batal\\s*daftar|cancel\\s*registration|取消)$/i.test(rawNorm)
);

const isGreeting = (words <= 2) && ("""

code = code.replace(intent_needle, intent_add)

# Add Fast-Path handlers for CANCEL and MENU
fp_needle = "if (isGreeting) {"
fp_add = """if (isCancelCommand) {
    // If in registration, cancel it
    if (session && session.reg_step) {
      session = null;
    }
    fastOutput = isMember
      ? `❌ Request cancelled, ${memberName}. How else can I assist you today? 😊`
      : `❌ Registration cancelled. You can resume anytime by replying *Sign up*! 😊\\n\\nHow else can I help you today?`;
    isFastPath = true;
  }
  else if (isHelp) {
    if (isMember) {
      fastOutput = `✨ *${brandName} Concierge Menu* ✨\\n\\nHere are quick commands you can type anytime:\\n\\n• *QR* / *Card* — View your official Member Card\\n• *Points* / *Balance* — Check live points & rebates\\n• *Vouchers* — View your active vouchers\\n• *Outlets* — Find store locations & operating hours\\n• *Promos* — Explore latest deals & campaigns\\n• *RESET* — Start a fresh chat session\\n\\nHow can I help you today, ${memberName}? 😊`;
    } else {
      fastOutput = `✨ *Welcome to ${brandName}!* ✨\\n\\nHere are quick commands you can type anytime:\\n\\n• *Sign up* — Register in 1 minute to earn points & welcome rewards 🎁\\n• *Outlets* — Find our store locations & opening hours 📍\\n• *Promos* — View today's special deals & offers 🔥\\n• *RESET* — Start a fresh chat session 🔄\\n\\nReply *Sign up* to get started! 😊`;
    }
    isFastPath = true;
  }
  else if (isGreeting) {"""

code = code.replace(fp_needle, fp_add)
clf['parameters']['jsCode'] = code
print("Updated Classifier with CANCEL and MENU/HELP!")

clean_payload = {
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print("PUT status:", res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print("Activate status:", act.status_code)
