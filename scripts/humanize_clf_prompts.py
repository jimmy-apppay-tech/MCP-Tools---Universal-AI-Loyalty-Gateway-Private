import requests

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()
clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# 1. Update getFieldPrompt signature and implementation
pos = code.find('function getFieldPrompt')
end_pos = code.find('function validateAndFormatInput')
assert pos != -1 and end_pos != -1, "getFieldPrompt not found"

new_getFieldPrompt = """function getFieldPrompt(field, currentPhone, currentReg, prevFieldKey, prevInput) {
  const name = field.field_name || field.field_key;
  const key = field.field_key;
  const isReq = field.is_required !== false;
  const reqSuffix = isReq ? '' : ' (or reply *Skip*)';

  // Natural, human conversational acknowledgments based on what the user just submitted
  let ack = '';
  if (prevFieldKey === 'fullname' || prevFieldKey === 'name') {
    const fName = String(currentReg?.fullname || prevInput || '').trim();
    ack = fName ? `Nice to meet you, ${fName}! 😊\\n\\n` : `Got your name! 😊\\n\\n`;
  } else if (prevFieldKey === 'contact' || prevFieldKey === 'phone' || prevFieldKey === 'mobile') {
    const cleanP = String(currentReg?.contact || prevInput || '').replace(/\\D/g, '');
    if (cleanP && cleanP !== currentPhone) {
      ack = `Got it, updated your number to +${cleanP}! 👍\\n\\n`;
    } else {
      ack = `Awesome, using this WhatsApp number! 👍\\n\\n`;
    }
  } else if (prevFieldKey === 'gender') {
    ack = `Noted! 👍\\n\\n`;
  } else if (prevFieldKey === 'birthday') {
    ack = `Recorded! 🎂\\n\\n`;
  } else if (prevFieldKey === 'state' || prevFieldKey === 'state_code') {
    ack = `Great area! 📍\\n\\n`;
  } else if (prevFieldKey === 'referral_by' || prevFieldKey === 'referral_code') {
    ack = `Referral recorded! 🎁\\n\\n`;
  } else if (prevFieldKey === 'password' || prevFieldKey === 'pin') {
    ack = `Password saved! 🔒\\n\\n`;
  }

  if (key === 'fullname' || key === 'name') {
    return `${ack}What's your full name? (Or reply *cancel* anytime to abort)${reqSuffix}`;
  }
  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    return `${ack}We detected your mobile number as \`${currentPhone}\`. Is this the number you want to use? (Reply *YES* to confirm, or enter your preferred number)`;
  }
  if (key === 'gender') {
    return `${ack}Quick one — are you *Male* or *Female*?${reqSuffix}`;
  }
  if (key === 'birthday' || field.type === 'date') {
    return `${ack}When’s your birthday? We want to make sure you get your free birthday treats! 🎂\\n\\nJust reply with your birth date (e.g. 20/02/1998)${reqSuffix}`;
  }
  if (key === 'state' || key === 'state_code') {
    return `${ack}Which state are you currently living in? So we know which nearby outlet deals to show you! 📍 (e.g. Selangor, KL, Johor, Penang)${reqSuffix}`;
  }
  if (key === 'referral_by' || key === 'referral_code') {
    return `${ack}Do you have a friend's referral code or invite code? 🎁 (Reply with code, or reply *No* to skip)`;
  }
  if (key === 'password' || key === 'pin') {
    return `${ack}Almost done! Set a password for your member account (at least 6 characters): 🔒`;
  }
  if (key === 'password_confirm' || key === 'confirm_password') {
    return `${ack}Just to be sure, please re-enter your password once more to confirm: 🔒`;
  }
  if (key === 'email' || field.type === 'email') {
    return `${ack}What is your email address? (For digital receipts and vouchers)${reqSuffix}`;
  }
  return `${ack}Please share your *${name}*${reqSuffix}:`;
}

"""

code = code[:pos] + new_getFieldPrompt + code[end_pos:]

# 2. Update getFieldPrompt caller to pass currField.field_key and valRes.val
old_caller = "const promptForNext = getFieldPrompt(nextField, phone, reg);"
new_caller = "const promptForNext = getFieldPrompt(nextField, phone, reg, currField.field_key, valRes.val);"
assert old_caller in code, "old_caller not found"
code = code.replace(old_caller, new_caller, 1)

# 3. Update fastOutput for submission
old_sub = "fastOutput = `Submitting your registration... ⏳`;"
new_sub = "fastOutput = `Setting up your new member account now... 🎉 ⏳`;"
if old_sub in code:
    code = code.replace(old_sub, new_sub, 1)

clf['parameters']['jsCode'] = code

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Updated classifier with warm, natural human prompts! Status:', res.status_code)
