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

# 1. Clean getFieldPrompt: It should only return prompt strings!
clean_getFieldPrompt = """function getFieldPrompt(field, currentPhone, currentReg, prevFieldKey, prevInput) {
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
    return `What's your full name? (letters only)${reqSuffix}`;
  }
  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    return `${ack}We detected your mobile number as \`${currentPhone}\`. Is this the number you want to use? (Reply *YES* to confirm, or enter your preferred number)`;
  }
  if (key === 'gender') {
    return `${ack}Quick one â€” are you *Male* or *Female*?${reqSuffix}`;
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
}"""

# 2. Clean validateAndFormatInput: Contains all validation AND the Universal Smart FAQ Intercepts!
clean_validateAndFormatInput = """function validateAndFormatInput(field, input, regData, currentPhone) {
  const key = field.field_key;
  const trimmed = input.trim();
  const isReq = field.is_required !== false;

  // Global helper for conversational questions & objections
  const isQuestionOrObjection = (str) => {
    return /[?]/i.test(str) ||
      /^(?:why|how|what|who|when|where|can|is|are|do|does|kenapa|mengapa|bila|macam\\s*mana|apa|sebab|pasal|for\\s*what)\\b/i.test(str) ||
      /(?:need|collect|ask|simpan|minta|nak|guna|use)\\s+(?:my|the|for)?/i.test(str);
  };

  if (!isReq && (trimmed.toLowerCase() === 'no' || trimmed.toLowerCase() === 'none' || trimmed.toLowerCase() === 'skip' || trimmed.toLowerCase() === 'tiada' || CANCEL.test(trimmed))) {
    return { ok: true, val: '' };
  }

  // 1. FULL NAME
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

  // 2. CONTACT / PHONE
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
    let cleanPhone = trimmed.replace(/\\D/g, '');
    if (cleanPhone.startsWith('0')) {
      cleanPhone = '60' + cleanPhone.slice(1);
    } else if (!cleanPhone.startsWith('60') && cleanPhone.length <= 10 && cleanPhone.length >= 8) {
      cleanPhone = '60' + cleanPhone;
    }
    if (cleanPhone.length >= 9 && cleanPhone.length <= 16) {
      return { ok: true, val: cleanPhone };
    }
    return { ok: false, err: `Please enter a valid mobile number (e.g. 0123456789) or reply *YES* to use \`${currentPhone}\`.` };
  }

  // 3. GENDER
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

  // 4. BIRTHDAY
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

  // 5. STATE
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

  // 6. REFERRAL CODE
  if (key === 'referral_by' || key === 'referral_code') {
    if (isQuestionOrObjection(trimmed) || /(?:referral|ref|invite|code|kawan)/i.test(trimmed)) {
      return {
        ok: false,
        err: `A referral code is given by a friend who invited you so you both receive bonus reward points! 🎁✨\\n\\nIf you don't have one, no worries at all â€” just reply *NO* or *SKIP* to continue!`
      };
    }
    return { ok: true, val: trimmed };
  }

  // 7. PASSWORD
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
  }

  // 8. PASSWORD CONFIRM
  if (key === 'password_confirm' || key === 'confirm_password') {
    if (trimmed !== regData.password) {
      return { ok: false, err: `Passwords do not match! ⚠️\\n\\nPlease re-enter your password:` };
    }
    return { ok: true, val: trimmed };
  }

  // 9. EMAIL
  if (key === 'email' || field.type === 'email') {
    if (!/^[^\s@]+@[^\s@]+\\.[^\s@]+$/.test(trimmed)) {
      return { ok: false, err: `Please enter a valid email address (e.g. name@example.com).` };
    }
    return { ok: true, val: trimmed };
  }

  if (isReq && trimmed.length === 0) {
    return { ok: false, err: `This field is required. Please provide your ${field.field_name || key}:` };
  }

  return { ok: true, val: trimmed };
}"""

idx_p_start = code.find("function getFieldPrompt(")
idx_v_end = code.find("const dynamicProfileFields =")

if idx_p_start == -1 or idx_v_end == -1:
    print(f"Error finding function boundaries: idx_p_start={idx_p_start}, idx_v_end={idx_v_end}")
    exit(1)

code_fixed = code[:idx_p_start] + clean_getFieldPrompt + "\n\n" + clean_validateAndFormatInput + "\n\n" + code[idx_v_end:]
target_node['parameters']['jsCode'] = code_fixed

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
    print("Successfully fixed ReferenceError trimmed and deployed to n8n!")
    with open('clf_code_current.js', 'w', encoding='utf-8') as f:
        f.write(code_fixed)
