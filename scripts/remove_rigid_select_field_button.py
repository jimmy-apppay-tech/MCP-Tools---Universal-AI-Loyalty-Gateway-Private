import requests
import json

API_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': API_KEY}
wf = requests.get(url, headers=headers).json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# ---------------------------------------------------------------------------
# 1. Expand tryExtractFieldAndValue regex to handle 'wan', 'wanna', 'mau', etc.
# ---------------------------------------------------------------------------
old_extract_fn = """function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:i\s+(?:want|would\s+like)\s+to\s+|please\s+)?(?:change|update|edit|set|tukar|kemaskini)\s+(?:my\s+)?(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin|birthday|birth\s*date|dob|phone|mobile|contact)\s*(?:to|ke|jadi|as|=)?\s*(.*)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: (m1[2] || '').trim() };
  }
  const m2 = text.match(/^(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin|birthday|birth\s*date|dob|phone|mobile|contact)\s*(?:to|ke|jadi|as|=|:)?\s*(.*)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: (m2[2] || '').trim() };
  }
  return null;
}"""

new_extract_fn = """function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:i\s+(?:want|wan|wanna|would\s+like|mau|nak)\s+to\s+|please\s+|tolong\s+)?(?:change|update|edit|set|tukar|kemaskini|ubah)\s+(?:my\s+)?(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin|birthday|birth\s*date|dob|phone|mobile|contact)\s*(?:to|ke|jadi|as|=|:)?\s*(.*)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: (m1[2] || '').trim() };
  }
  const m2 = text.match(/^(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin|birthday|birth\s*date|dob|phone|mobile|contact)\s*(?:to|ke|jadi|as|=|:)?\s*(.*)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: (m2[2] || '').trim() };
  }
  return null;
}"""

if old_extract_fn in code:
    code = code.replace(old_extract_fn, new_extract_fn)
    print("1. Upgraded tryExtractFieldAndValue regex successfully!")
else:
    print("Warning: old_extract_fn not found!")

# ---------------------------------------------------------------------------
# 2. In EDIT PROFILE TRIGGER: Remove the rigid list menu and show clean conversational text
# ---------------------------------------------------------------------------
old_profile_trigger = """    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;

      const profileInfoText = `👤 *Your Current Profile Info:*\\n\\n• *Name:* ${curName}\\n• *Phone:* +${curPhone}\\n• *Birthday:* ${curBday}\\n• *State:* ${curState}\\n• *Member ID:* #${curId}\\n\\nTap below to select which field to edit:`;

      const fieldRows = editableFields.map(f => {
        let displayName = f.name;
        if (f.key === 'fullname') displayName = 'Full Name';
        else if (f.key === 'state_code' || f.key === 'state') displayName = 'State';
        else if (f.key.includes('pass') || f.key.includes('pin')) displayName = 'Password';
        return {
          id: 'field_sel_' + f.key,
          title: displayName.slice(0, 24),
          description: ('Update your ' + displayName).slice(0, 72)
        };
      });

      if (fieldRows.length > 0) {
        isInteractiveMenu = true;
        interactiveMenuPayload = {
          messaging_product: 'whatsapp',
          recipient_type: 'individual',
          type: 'interactive',
          interactive: {
            type: 'list',
            header: {
              type: 'text',
              text: 'EDIT PROFILE 👤'
            },
            body: {
              text: profileInfoText
            },
            footer: {
              text: 'Tap below to select a field'
            },
            action: {
              button: 'Select Field 📝',
              sections: [
                {
                  title: 'EDITABLE FIELDS',
                  rows: fieldRows
                }
              ]
            }
          }
        };
        session.interactive_items = [interactiveMenuPayload];
      }

      fastOutput = profileInfoText;
      isFastPath = true;
    }"""

new_profile_trigger = """    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;

      fastOutput = `👤 *Your Current Profile Info:*\\n\\n` +
        `• *Name:* ${curName}\\n` +
        `• *Phone:* +${curPhone}\\n` +
        `• *Birthday:* ${curBday}\\n` +
        `• *State:* ${curState}\\n` +
        `• *Member ID:* #${curId}\\n\\n` +
        `You can update your *Full Name*, *State*, or *Password*.\\n\\n` +
        `👉 Just reply with what you'd like to change!\\n` +
        `_Example:_ *"change name to ${curName}"* or *"change state to Selangor"*\\n\\n` +
        `_(Note: For account security, Birthday & Phone Number are protected and require Customer Support)_`;
      isFastPath = true;
    }"""

if old_profile_trigger in code:
    code = code.replace(old_profile_trigger, new_profile_trigger)
    print("2. Removed rigid list menu from EDIT PROFILE TRIGGER!")
else:
    print("Warning: old_profile_trigger not found!")

# ---------------------------------------------------------------------------
# 3. In select_field state: if user input matches a field or locked field, handle gracefully
# ---------------------------------------------------------------------------
old_select_field_fallback = """        fastOutput = `Please select an editable field from your CRM profile:\\n${getEditableFieldsPromptList()}\\n\\n(Or reply *Cancel* to exit).`;
          isFastPath = true;"""

new_select_field_fallback = """        fastOutput = `Which field would you like to update?\\n\\n• *Full Name*\\n• *State*\\n• *Password*\\n\\n👉 Just reply with your new info (e.g. *"change name to Jimmy"*) or reply *Cancel* to exit. 😊`;
          isFastPath = true;"""

if old_select_field_fallback in code:
    code = code.replace(old_select_field_fallback, new_select_field_fallback)
    print("3. Replaced select_field fallback prompt!")
else:
    print("Warning: old_select_field_fallback not found!")

clf['parameters']['jsCode'] = code

# ---------------------------------------------------------------------------
# 4. Deploy updated workflow to n8n
# ---------------------------------------------------------------------------
payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

put_res = requests.put(url, headers=headers, json=payload)
print(f"Deploy status: {put_res.status_code}")
if put_res.status_code == 200:
    print("Workflow qbs6EG2nSNfcB4w2 successfully updated and deployed without rigid button!")
else:
    print("Deploy failed:", put_res.text[:500])
