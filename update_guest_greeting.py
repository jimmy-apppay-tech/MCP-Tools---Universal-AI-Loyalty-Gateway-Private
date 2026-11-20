import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# Target greeting block:
old_greeting = """if (isGreeting) {
    const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = isMember
      ? `${g}, ${memberName}! ✨ How can I help you today?`
      : `${g}! ✨ Welcome to ${brandName}. How can I help you today?`;
    isFastPath = true;
  }"""

# New greeting with [MSG_SPLIT] bubble inviting guest to sign up:
new_greeting = """if (isGreeting) {
    const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = isMember
      ? `${g}, ${memberName}! ✨ How can I help you today?`
      : `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]Would you like to register as our member? Reply *Sign up* to unlock welcome rewards and start earning points! 🎁✨\\n\\nOr feel free to ask about our store locations or today's deals! 😊`;
    isFastPath = true;
  }"""

if old_greeting in code:
    clf['parameters']['jsCode'] = code.replace(old_greeting, new_greeting)
    print("Replaced greeting successfully!")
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
else:
    print("Old greeting snippet not found!")
