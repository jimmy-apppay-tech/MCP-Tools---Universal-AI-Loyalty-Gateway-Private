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

# Define target snippet to replace
target_find = """  if (key === 'fullname' || key === 'name') {
    if (trimmed.length < 2 || /^\\d+$/.test(trimmed)) {
      return { ok: false, err: `Please provide a valid full name (letters only). 😊\\n\\nWhat's your full name?` };
    }
    return { ok: true, val: trimmed };
  }"""

enhanced_block = """  // Helper for conversational inquiries & objections during onboarding
  const isQuestionOrObjection = (str) => {
    return /[?]/i.test(str) ||
      /^(?:why|how|what|who|when|where|can|is|are|do|does|kenapa|mengapa|bila|macam\\s*mana|apa|sebab|pasal|for\\s*what)\\b/i.test(str) ||
      /(?:need|collect|ask|simpan|minta|nak|guna|use)\\s+(?:my|the|for)?/i.test(str);
  };

  if (key === 'fullname' || key === 'name') {
    if (isQuestionOrObjection(trimmed)) {
      return {
        ok: false,
        err: `We ask for your full name so our store staff can address you properly and personalize your member rewards! 😊\\n\\nWhat's your full name? (Or reply *cancel* to abort)`
      };
    }
    if (trimmed.length < 2 || /^\\d+$/.test(trimmed) || /[^\\p{L}\\s.'\\-]/u.test(trimmed)) {
      return { ok: false, err: `Please provide a valid full name (letters only). 😊\\n\\nWhat's your full name?` };
    }
    return { ok: true, val: trimmed };
  }

  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    if (CONFIRM.test(trimmed)) {
      return { ok: true, val: currentPhone };
    }
    if (isQuestionOrObjection(trimmed)) {
      return {
        ok: false,
        err: `Your mobile number serves as your *Member ID at our store counter* so cashiers can instantly look up your membership and credit your points and cashback! 💳📲\\n\\n_(We respect your privacy and never spam)._\\n\\nReply *YES* to use this WhatsApp number (\`${currentPhone}\`), or enter your preferred number:`
      };
    }
    const cleanPhone = trimmed.replace(/\\D/g, '');
    if (cleanPhone.length >= 8 && cleanPhone.length <= 15) {
      return { ok: true, val: cleanPhone };
    }
    return { ok: false, err: `Please enter a valid mobile number (e.g. 0123456789) or reply *YES* to use \`${currentPhone}\`.` };
  }

  if (key === 'gender') {
    const g = trimmed.toLowerCase();
    if (['female', 'f', 'perempuan', 'wanita', '女'].includes(g)) return { ok: true, val: 'Female' };
    if (['male', 'm', 'lelaki', '男'].includes(g)) return { ok: true, val: 'Male' };

    if (isQuestionOrObjection(trimmed)) {
      return {
        ok: false,
        err: `We ask for your gender so we can recommend *exclusive member perks, promotions, and deals tailored to you*! 🛍️✨\\n\\nPlease reply with *Male* or *Female*:`
      };
    }
    return { ok: false, err: `Please reply with *Male* or *Female* for gender. 😊` };
  }

  if (key === 'birthday' || field.type === 'date') {
    if (isQuestionOrObjection(trimmed) || /(?:birthday|birthdate|dob|tarikh\\s*lahir|bday)/i.test(trimmed)) {
      return {
        ok: false,
        err: `We ask for your birthday so Oasis can automatically credit your *free birthday treats & vouchers* during your birthday month! 🎂🎁✨\\n\\n_(We only use this to send you rewards and never share your details)._\\n\\nTo receive your birthday rewards, just reply with your birth date (e.g. *20/02/1998*):`
      };
    }

    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }

  if (key === 'state' || key === 'state_code') {
    if (isQuestionOrObjection(trimmed) || /(?:state|negeri|location|stay|tinggal|where)/i.test(trimmed)) {
      return {
        ok: false,
        err: `We ask for your state so we can show you *nearby outlet promotions, operating hours, and location-exclusive vouchers*! 📍🗺️\\n\\nWhich Malaysian state do you reside in? (e.g. *Selangor, KL, Johor, Penang*):`
      };
    }
    const resolved = resolveState(trimmed);
    if (resolved) return { ok: true, val: resolved };
    return { ok: false, err: `Please enter a valid Malaysian state (e.g. Selangor, KL, Johor, Penang, Perak, Sabah, Sarawak). 😊` };
  }

  if (key === 'referral_by' || key === 'referral_code') {
    if (isQuestionOrObjection(trimmed) || /(?:referral|ref|invite|code|kawan)/i.test(trimmed)) {
      return {
        ok: false,
        err: `A referral code is given by a friend who invited you so you both receive bonus reward points! 🎁✨\\n\\nIf you don't have one, no worries at all â€” just reply *NO* or *SKIP* to continue!`
      };
    }
    return { ok: true, val: trimmed };
  }

  if (key === 'password' || key === 'pin') {
    if (isQuestionOrObjection(trimmed) || /(?:password|pin|kata\\s*laluan|pass)/i.test(trimmed)) {
      return {
        ok: false,
        err: `This password protects your *loyalty wallet & point redemptions* whenever you log into our member portal or app! 🔒🛡️\\n\\nPlease create a password (minimum 6 characters):`
      };
    }
    if (trimmed.length < 6) {
      return { ok: false, err: `Password must be at least 6 characters. Please enter a password: 🔒` };
    }
    return { ok: true, val: trimmed };
  }"""

# Find the start and end of validateAndFormatInput
idx_start = code.find("if (key === 'fullname' || key === 'name') {")
idx_end = code.find("if (key === 'password_confirm' || key === 'confirm_password') {")

if idx_start == -1 or idx_end == -1:
    print(f"Error: Could not locate bounds! idx_start={idx_start}, idx_end={idx_end}")
    exit(1)

code_updated = code[:idx_start] + enhanced_block + "\n\n  " + code[idx_end:]
target_node['parameters']['jsCode'] = code_updated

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
    print("Successfully deployed Universal Smart FAQ Intercept across all fields to live n8n!")
