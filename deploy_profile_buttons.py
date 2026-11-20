import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        code = n['parameters']['jsCode']
        break

# 1. Update confirmation prompt in processFieldValue (lines ~847-853) to use interactive quick action buttons
old_confirm_block = """  if (isValid && ep.stage !== 'input_password_confirm') {
    ep.new_value = formattedVal;
    ep.stage = 'confirm';
    fastOutput = `You are updating your ${fName} from:\\n"${oldVal}" ➔ "${formattedVal}"\\n\\nType *CONFIRM* to proceed, or *CANCEL* to abort.`;
    isFastPath = true;
  }"""

new_confirm_block = """  if (isValid && ep.stage !== 'input_password_confirm') {
    ep.new_value = formattedVal;
    ep.stage = 'confirm';
    const confirmBody = `You are updating your ${fName} from:\\n"${oldVal}" ➔ "${formattedVal}"\\n\\nPlease confirm below to proceed:`;
    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: confirmBody },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_profile_confirm', title: 'Confirm Update ✅' } },
            { type: 'reply', reply: { id: 'btn_profile_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = confirmBody;
    isFastPath = true;
  }"""

assert old_confirm_block in code, "old_confirm_block not found"
code = code.replace(old_confirm_block, new_confirm_block, 1)

# 2. Update ep.stage === 'confirm' to accept button click 'btn_profile_confirm' or 'btn_profile_cancel'
old_stage_confirm = """  else if (ep.stage === 'confirm') {
    if (/^confirm$/i.test(trimmed) || CONFIRM.test(trimmed)) {"""

new_stage_confirm = """  else if (ep.stage === 'confirm') {
    if (interactiveId === 'btn_profile_cancel' || CANCEL.test(trimmed)) {
      delete sd.sessions[phone];
      fastOutput = `Profile update cancelled. How else can I help you today? 😊`;
      isFastPath = true;
    } else if (interactiveId === 'btn_profile_confirm' || /^confirm$/i.test(trimmed) || CONFIRM.test(trimmed)) {"""

assert old_stage_confirm in code, "old_stage_confirm not found"
code = code.replace(old_stage_confirm, new_stage_confirm, 1)

# 3. Update initial edit profile prompt (at bottom of file) to show 1-tap Interactive List Picker
old_prompt_block = """    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;
      const optList = getEditableFieldsPromptList();

      fastOutput = `Here is your current profile info:\\n\\n• *Name:* ${curName}\\n• *Phone:* +${curPhone}\\n• *Birthday:* ${curBday}\\n• *State:* ${curState}\\n• *Member ID:* #${curId}\\n\\nWhich field would you like to edit?\\n${optList}`;
      isFastPath = true;
    }"""

new_prompt_block = """    if (!fastOutput) {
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

assert old_prompt_block in code, "old_prompt_block not found"
code = code.replace(old_prompt_block, new_prompt_block, 1)

# 4. In ep.stage === 'select_field', handle field_sel_ interactiveId
old_select_stage = """  else if (ep.stage === 'select_field') {
    const directExt = tryExtractFieldAndValue(trimmed);"""

new_select_stage = """  else if (ep.stage === 'select_field') {
    let cleanFieldChoice = trimmed;
    if (interactiveId.startsWith('field_sel_')) {
      cleanFieldChoice = interactiveId.replace('field_sel_', '').trim();
    }
    const directExt = tryExtractFieldAndValue(trimmed);"""

assert old_select_stage in code, "old_select_stage not found"
code = code.replace(old_select_stage, new_select_stage, 1)

# Also check cleanFieldChoice in matchProfileField:
old_match_call = """        const selectedField = matchProfileField(trimmed);"""
new_match_call = """        const selectedField = matchProfileField(cleanFieldChoice);"""
assert old_match_call in code, "old_match_call not found"
code = code.replace(old_match_call, new_match_call, 1)

for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        n['parameters']['jsCode'] = code

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put(url, headers=headers, json=payload)
print('Deployed interactive buttons & list for Edit Profile, status:', res.status_code)
