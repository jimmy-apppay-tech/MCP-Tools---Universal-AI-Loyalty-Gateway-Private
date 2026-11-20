import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# 1. Update the initial signup message to show the All-in-One prompt
old_signup_msg = """    const firstField = activeRegSchema[0] || { field_key: 'fullname', field_name: 'Full Name' };
    session = { reg_field_idx: 0, reg_step: firstField.field_key, reg_data: {}, ts: NOW };
    sd.sessions[phone] = session;
    fastOutput = `Great, let's get you signed up! 🎉\\n\\nWhat's your full name? (Reply *cancel* anytime to abort)`;
    isFastPath = true;"""

new_signup_msg = """    session = { reg_step: 'all_in_one', reg_data: {}, ts: NOW };
    sd.sessions[phone] = session;
    fastOutput = `🎉 *Welcome to ${brandName}!*\\n\\nTo set up your membership in seconds, please reply with your details in this format:\\n\\n👉 *Full Name, Gender, Birthday (DD/MM/YYYY), State, Password*\\n\\n*Example:*\\nJimmy Kim, Male, 28/02/2002, Perak, 123456\\n\\n_(Reply *cancel* anytime to abort)_`;
    isFastPath = true;"""

js = js.replace(old_signup_msg, new_signup_msg)

# 2. Add All-in-One parser right inside the registration state machine
# If user is in registration, check if their input contains comma or multiple values
all_in_one_parser = """// Helper to parse all-in-one registration input (e.g. "Jimmy Kim, Male, 28/02/2002, Perak, 123456")
function tryParseAllInOneRegistration(text, currentPhone) {
  if (!text) return null;
  const parts = text.split(/[,|\\n]+/).map(s => s.trim()).filter(Boolean);
  if (parts.length < 3) return null; // Need at least name, gender/state, and bday/pwd

  let name = null;
  let gender = null;
  let bday = null;
  let state = null;
  let pwd = null;
  let referral = null;

  for (const part of parts) {
    // 1. Birthday (DD/MM/YYYY or DD-MM-YYYY)
    if (!bday && /\\b\\d{1,2}[\\/\\-\\.]\\d{1,2}[\\/\\-\\.]\\d{4}\\b/.test(part)) {
      const parsedBday = parseAndValidateBirthday(part);
      if (parsedBday) { bday = parsedBday; continue; }
    }
    // 2. Gender (Male / Female / Lelaki / Perempuan)
    if (!gender && /^(?:male|female|m|f|lelaki|perempuan)$/i.test(part)) {
      gender = /^(?:female|f|perempuan)$/i.test(part) ? 'Female' : 'Male';
      continue;
    }
    // 3. State
    if (!state) {
      const st = resolveState(part);
      if (st) { state = st; continue; }
    }
    // 4. Referral Code
    if (!referral && /^(?:ref|referral|code)?\\s*[0-9A-Z]{5,8}$/i.test(part) && !/\\d{6}/.test(part)) {
      referral = part;
      continue;
    }
    // 5. Name (usually first alphabetic non-state part)
    if (!name && /^[a-zA-Z\\s'.]{2,40}$/.test(part) && !resolveState(part) && !/^(?:male|female)$/i.test(part)) {
      name = part;
      continue;
    }
    // 6. Password (remaining part, especially if alphanumeric or at end)
    if (!pwd && part.length >= 4) {
      pwd = part;
      continue;
    }
  }

  // Fallbacks by order if fields weren't strictly matched by regex
  if (!name && parts[0]) name = parts[0];
  if (!pwd && parts[parts.length - 1] && parts[parts.length - 1] !== name && parts[parts.length - 1] !== state) {
    pwd = parts[parts.length - 1];
  }

  return { name, gender, bday, state, pwd, referral };
}
"""

# Insert all_in_one_parser before registration state machine
js = js.replace("// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)", all_in_one_parser + "\n// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)")

# 3. Add handling inside the state machine for all_in_one
old_guest_sm = """if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {
  const trimmedInput = userText.trim();
  
  if (CANCEL.test(trimmedInput)) {
    delete sd.sessions[phone];
    fastOutput = `Registration cancelled. Let me know whenever you'd like to sign up! 😊`;
    isFastPath = true;
  } else if (session.reg_step === 'review_confirmation') {"""

new_guest_sm = """if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {
  const trimmedInput = userText.trim();
  
  if (CANCEL.test(trimmedInput)) {
    delete sd.sessions[phone];
    fastOutput = `Registration cancelled. Let me know whenever you'd like to sign up! 😊`;
    isFastPath = true;
  } else if (session.reg_step === 'all_in_one' || trimmedInput.includes(',') || trimmedInput.includes('\\n')) {
    const parsed = tryParseAllInOneRegistration(trimmedInput, phone);
    if (parsed && parsed.name && (parsed.bday || parsed.state || parsed.pwd)) {
      session.reg_data = session.reg_data || {};
      if (parsed.name) session.reg_data.fullname = parsed.name;
      if (parsed.gender) session.reg_data.gender = parsed.gender;
      if (parsed.bday) session.reg_data.birthday = parsed.bday;
      if (parsed.state) session.reg_data.state_code = parsed.state;
      if (parsed.pwd) {
        session.reg_data.password = parsed.pwd;
        session.reg_data.password_confirm = parsed.pwd;
      }
      if (parsed.referral) session.reg_data.referral_by = parsed.referral;
      session.reg_data.contact = phone;

      // Check if any required field is still missing
      const missing = [];
      if (!session.reg_data.fullname) missing.push('Full Name');
      if (!session.reg_data.gender) missing.push('Gender');
      if (!session.reg_data.birthday) missing.push('Birthday (DD/MM/YYYY)');
      if (!session.reg_data.state_code) missing.push('State');
      if (!session.reg_data.password) missing.push('Password');

      if (missing.length > 0) {
        fastOutput = `Got most of your details! 👍\\n\\nJust missing: *${missing.join(', ')}*.\\nPlease reply with your ${missing[0]}:`;
        session.reg_step = missing[0].toLowerCase().includes('name') ? 'fullname' :
                           missing[0].toLowerCase().includes('gender') ? 'gender' :
                           missing[0].toLowerCase().includes('birth') ? 'birthday' :
                           missing[0].toLowerCase().includes('state') ? 'state_code' : 'password';
        isFastPath = true;
      } else {
        // All set! Immediately jump to the Review & Confirmation Gate!
        session.reg_step = 'review_confirmation';
        const fName = session.reg_data.fullname;
        const fPhone = session.reg_data.contact || phone;
        const fGender = session.reg_data.gender;
        const fBday = session.reg_data.birthday;
        const fState = session.reg_data.state_code;
        const fRef = session.reg_data.referral_by || 'None';

        fastOutput = `📋 *Please review your registration details:*\\n\\n` +
          `• *Full Name:* ${fName}\\n` +
          `• *Mobile Number:* +${fPhone}\\n` +
          `• *Gender:* ${fGender}\\n` +
          `• *Birthday:* ${fBday} 🎂\\n` +
          `• *State:* ${fState} 📍\\n` +
          `• *Referral:* ${fRef}\\n\\n` +
          `Everything look good?\\n\\n👉 Reply *CONFIRM* to create your member account!\\n(Or reply *CANCEL* to start over).`;
        isFastPath = true;
      }
    } else {
      fastOutput = `Please reply with your details in this format:\\n\\n👉 *Full Name, Gender, Birthday (DD/MM/YYYY), State, Password*\\n\\nExample:\\nJimmy Kim, Male, 28/02/2002, Perak, 123456`;
      isFastPath = true;
    }
  } else if (session.reg_step === 'review_confirmation') {"""

js = js.replace(old_guest_sm, new_guest_sm)

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
