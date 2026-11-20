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

# Target the registration state machine
old_target = """// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)
if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {"""

# Let's inspect from that point to the end of the registration block
start_idx = code.find(old_target)
end_target = "// ----------------------------------------------------------------------------\n// PIN AUTHENTICATION & SETUP STATE MACHINE"
end_idx = code.find(end_target, start_idx)

if start_idx == -1 or end_idx == -1:
    print(f"Error locating state machine block! start={start_idx}, end={end_idx}")
    exit(1)

new_state_machine = """// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)
if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {
  const trimmedInput = userText.trim();
  
  if (CANCEL.test(trimmedInput)) {
    delete sd.sessions[phone];
    fastOutput = `Registration cancelled. Let me know whenever you'd like to sign up! 😊`;
    isFastPath = true;
  } else if (session.reg_step === 'review_confirmation') {
    // Stage: Final user review & confirmation gate
    if (CONFIRM.test(trimmedInput) || /^(?:yes|confirm|proceed|ok|okay|betul|ya|setuju|submit)$/i.test(trimmedInput)) {
      isRegistrationSubmission = true;
      const reg = session.reg_data || {};
      const STATE_TO_CODE = {
        'Johor': 'JHR', 'Kedah': 'KDH', 'Kelantan': 'KTN', 'Melaka': 'MLK',
        'Negeri Sembilan': 'NSN', 'Pahang': 'PHG', 'Pulau Pinang': 'PNG', 'Perak': 'PRK',
        'Perlis': 'PLS', 'Selangor': 'SGR', 'Terengganu': 'TRG', 'Sabah': 'SBH',
        'Sarawak': 'SWK', 'Kuala Lumpur': 'KL', 'Labuan': 'LBN', 'Putrajaya': 'PJY'
      };
      
      const rawState = reg.state_code || reg.state || '';
      const stateCode = STATE_TO_CODE[rawState] || rawState || 'KL';

      registrationData = {
        action: 'register',
        ...reg,
        contact: reg.contact || phone,
        state: rawState,
        state_code: stateCode
      };
      delete sd.sessions[phone];
      fastOutput = `Setting up your new member account now... 🎉 ⏳`;
      isFastPath = true;
    } else {
      // User didn't confirm or wants to change
      fastOutput = `Please reply *CONFIRM* to complete your registration, or reply *CANCEL* if you wish to start over. 😊`;
      isFastPath = true;
    }
  } else if (anyIntent && !CONFIRM.test(trimmedInput)) {
    // If user asked an explicit brand intent (e.g. 'outlet', 'promo', 'balance', 'stamps') instead of filling the form,
    // abort/pause registration so the intent can be fulfilled naturally!
    delete sd.sessions[phone];
    // Let execution fall through to intent handlers below!
  } else {
    session.ts = NOW;
    const reg = session.reg_data ??= {};
    
    // Support legacy reg_step fallback or dynamic index
    let currIdx = (session.reg_field_idx !== undefined) 
      ? Number(session.reg_field_idx) 
      : activeRegSchema.findIndex(f => f.field_key === session.reg_step || f.field_key === 'fullname');
    if (currIdx < 0) currIdx = 0;

    const currField = activeRegSchema[currIdx];

    if (currField) {
      const valRes = validateAndFormatInput(currField, userText, reg, phone);
      if (!valRes.ok) {
        fastOutput = valRes.err;
        isFastPath = true;
      } else {
        const isPhoneField = (currField.field_key === 'contact' || currField.field_key === 'phone' || currField.field_key === 'mobile');
        reg[currField.field_key] = valRes.val;
        const nextIdx = currIdx + 1;

        if (nextIdx < activeRegSchema.length) {
          session.reg_field_idx = nextIdx;
          session.reg_step = activeRegSchema[nextIdx].field_key;
          const nextField = activeRegSchema[nextIdx];
          const promptForNext = getFieldPrompt(nextField, phone, reg, currField.field_key, valRes.val);

          if (isPhoneField) {
            // Trigger instant CRM phone availability verification!
            isPhoneAvailabilityCheck = true;
            phoneToCheck = valRes.val;
            nextFieldPrompt = promptForNext;
            isFastPath = false;
          } else {
            fastOutput = promptForNext;
            isFastPath = true;
          }
        } else {
          // All fields filled! Move to Summary Review & Confirmation Gate
          session.reg_step = 'review_confirmation';
          session.reg_field_idx = activeRegSchema.length;

          const fName = reg.fullname || 'Friend';
          const fPhone = reg.contact || phone;
          const fGender = reg.gender || 'Not specified';
          const fBday = reg.birthday || 'Not specified';
          const fState = reg.state_code || reg.state || 'Not specified';
          const fRef = reg.referral_by || 'None';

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
      }
    }
  }

  if (!isRegistrationSubmission && sd.sessions[phone]) {
    sd.sessions[phone] = session;
  }
}
"""

code_updated = code[:start_idx] + new_state_machine + "\n" + code[end_idx:]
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
    print("Successfully added Pre-Registration Review & Confirmation Gate to n8n!")
    with open('clf_code_current.js', 'w', encoding='utf-8') as f:
        f.write(code_updated)
