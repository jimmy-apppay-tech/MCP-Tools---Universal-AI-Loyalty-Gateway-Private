import re

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update matchProfileField and add helpers
helper_target = '''function matchProfileField(userInput) {
  const clean = userInput.toLowerCase().replace(/[^a-z0-9]/g, '').trim();
  for (let i = 0; i < editableFields.length; i++) {
    const f = editableFields[i];
    const k = (f.key || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const n = (f.name || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    if (clean === String(i + 1) || clean === k || clean === n || n.includes(clean) || clean.includes(n)) {
      return f;
    }
  }
  return null;
}'''

helper_replacement = '''function matchProfileField(userInput) {
  const clean = userInput.toLowerCase().replace(/[^a-z0-9]/g, '').trim();
  for (let i = 0; i < editableFields.length; i++) {
    const f = editableFields[i];
    const k = (f.key || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const n = (f.name || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    if (clean === String(i + 1) || clean === k || clean === n || n.includes(clean) || clean.includes(n)) {
      return f;
    }
  }
  if (clean === 'name' || clean === 'nama' || clean === 'fullname') {
    return editableFields.find(f => f.key === 'fullname' || f.key === 'name');
  }
  if (clean === 'state' || clean === 'negeri' || clean === 'statecode') {
    return editableFields.find(f => f.key === 'state_code' || f.key === 'state');
  }
  if (clean === 'pass' || clean === 'pin' || clean === 'password' || clean === 'katalaluan') {
    return editableFields.find(f => f.key.includes('pass') || f.key.includes('pin'));
  }
  return null;
}

function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:change|update|edit|set|tukar|kemaskini)\\s+(?:my\\s+)?(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s+(?:to|ke|jadi|as|=)\\s+(.+)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: m1[2].trim() };
  }
  const m2 = text.match(/^(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s*(?:to|ke|jadi|as|=|:)\\s+(.+)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: m2[2].trim() };
  }
  return null;
}'''

assert helper_target in code, "helper_target not found!"
code = code.replace(helper_target, helper_replacement, 1)

# 2. Update isEditProfile to also detect direct "change my X to Y" commands even outside an active session!
old_edit_intent = '''const isEditProfile = isMember && (
  hasWord('edit profile', 'update profile', 'change profile', 'ubah profil', 'kemaskini profil', 'tukar maklumat', 'edit info', 'change info', 'update info') ||
  norm === 'edit profile' || norm === 'update profile' || norm === 'change profile' || norm === 'edit' || norm === 'update' || norm === 'ubah profil' || norm === 'kemaskini'
);'''

new_edit_intent = '''const directExtractedUpdate = isMember ? tryExtractFieldAndValue(userText.trim()) : null;
const isEditProfile = isMember && (
  Boolean(directExtractedUpdate) ||
  hasWord('edit profile', 'update profile', 'change profile', 'ubah profil', 'kemaskini profil', 'tukar maklumat', 'edit info', 'change info', 'update info') ||
  norm === 'edit profile' || norm === 'update profile' || norm === 'change profile' || norm === 'edit' || norm === 'update' || norm === 'ubah profil' || norm === 'kemaskini'
);'''

assert old_edit_intent in code, "old_edit_intent not found!"
code = code.replace(old_edit_intent, new_edit_intent, 1)

# 3. Update select_field stage in edit_profile state machine
select_field_target = '''  // 2. Stage: selecting which field to edit
  else if (ep.stage === 'select_field') {
    const matchedLocked = matchLockedField(trimmed);
    if (matchedLocked) {
      fastOutput = `${matchedLocked.name} cannot be changed online.\\n\\nYou can edit:\\n${getEditableFieldsPromptList()}\\n\\nWhich one would you like to update?`;
      isFastPath = true;
    } else {
      const selectedField = matchProfileField(trimmed);
      if (selectedField) {
        ep.field_obj = selectedField;
        ep.field_key = selectedField.key;
        ep.field_name = selectedField.name;
        ep.stage = 'input_value';

        if (selectedField.type === 'select' || selectedField.key.includes('state')) {
          fastOutput = `Which ${selectedField.name} do you reside in?\\n(e.g. Kuala Lumpur, Selangor, Johor, Penang, Perak, etc.)`;
        } else if (selectedField.type === 'password' || selectedField.key.includes('pass') || selectedField.key.includes('pin')) {
          fastOutput = `Please enter your new 6-digit ${selectedField.name}:`;
        } else {
          fastOutput = `What is your new ${selectedField.name}?`;
        }
        isFastPath = true;
      } else {
        fastOutput = `Please select an editable field from your CRM profile:\\n${getEditableFieldsPromptList()}\\n\\n(Or reply *Cancel* to exit).`;
        isFastPath = true;
      }
    }
  }'''

select_field_replacement = '''  // 2. Stage: selecting which field to edit (or directly providing new value)
  else if (ep.stage === 'select_field') {
    const directExt = tryExtractFieldAndValue(trimmed);
    if (directExt) {
      const matchedField = matchProfileField(directExt.fieldStr);
      if (matchedField) {
        ep.field_obj = matchedField;
        ep.field_key = matchedField.key;
        ep.field_name = matchedField.name;
        // Process value immediately!
        processFieldValue(directExt.valueStr, ep, checkCRM);
      } else {
        fastOutput = `Please select an editable field from your CRM profile:\\n${getEditableFieldsPromptList()}\\n\\n(Or reply *Cancel* to exit).`;
        isFastPath = true;
      }
    } else {
      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        fastOutput = `${matchedLocked.name} cannot be changed online.\\n\\nYou can edit:\\n${getEditableFieldsPromptList()}\\n\\nWhich one would you like to update?`;
        isFastPath = true;
      } else {
        const selectedField = matchProfileField(trimmed);
        if (selectedField) {
          ep.field_obj = selectedField;
          ep.field_key = selectedField.key;
          ep.field_name = selectedField.name;
          ep.stage = 'input_value';

          if (selectedField.type === 'select' || selectedField.key.includes('state')) {
            fastOutput = `Which ${selectedField.name} do you reside in?\\n(e.g. Kuala Lumpur, Selangor, Johor, Penang, Perak, etc.)`;
          } else if (selectedField.type === 'password' || selectedField.key.includes('pass') || selectedField.key.includes('pin')) {
            fastOutput = `Please enter your new 6-digit ${selectedField.name}:`;
          } else {
            fastOutput = `What is your new ${selectedField.name}?`;
          }
          isFastPath = true;
        } else {
          fastOutput = `Please select an editable field from your CRM profile:\\n${getEditableFieldsPromptList()}\\n\\n(Or reply *Cancel* to exit).`;
          isFastPath = true;
        }
      }
    }
  }'''

# 4. Helper function processFieldValue
process_field_helper = '''function processFieldValue(valInput, ep, checkCRM) {
  let isValid = false;
  let formattedVal = valInput.trim();
  const fKey = ep.field_key;
  const fName = ep.field_name;
  let oldVal = memberName;

  if (fKey === 'fullname' || fKey === 'name') {
    oldVal = checkCRM.member_name || memberName || 'Current Name';
    if (formattedVal.length < 2) {
      fastOutput = `Please enter a valid ${fName} (at least 2 characters):`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      isValid = true;
      formattedVal = formattedVal.replace(/[^a-zA-Z\\s@'./-]/g, '').trim();
    }
  } else if (fKey === 'state' || fKey === 'state_code') {
    oldVal = checkCRM.state || 'Current State';
    const resolved = resolveState(formattedVal);
    if (!resolved) {
      fastOutput = `Please enter a valid Malaysian state (e.g. Selangor, KL, Johor, Penang, Perak):`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      isValid = true;
      formattedVal = resolved;
    }
  } else if (fKey.includes('pass') || fKey.includes('pin')) {
    oldVal = '******';
    if (formattedVal.length < 6) {
      fastOutput = `${fName} must be at least 6 characters. Please try again:`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      ep.new_value = formattedVal;
      ep.stage = 'input_password_confirm';
      fastOutput = `Please re-enter your new ${fName} to confirm:`;
      isFastPath = true;
    }
  } else {
    if (formattedVal.length === 0) {
      fastOutput = `Please provide a value for ${fName}:`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      isValid = true;
    }
  }

  if (isValid && ep.stage !== 'input_password_confirm') {
    ep.new_value = formattedVal;
    ep.stage = 'confirm';
    fastOutput = `You are updating your ${fName} from:\\n"${oldVal}" ➔ "${formattedVal}"\\n\\nType *CONFIRM* to proceed, or *CANCEL* to abort.`;
    isFastPath = true;
  }
}
'''

# Put process_field_helper before if (isMember && session.edit_profile)
insert_marker = 'if (isMember && session.edit_profile) {'
assert insert_marker in code, "insert_marker not found!"
code = code.replace(insert_marker, process_field_helper + '\n' + insert_marker, 1)

assert select_field_target in code, "select_field_target not found!"
code = code.replace(select_field_target, select_field_replacement, 1)

# Also update input_value stage to call processFieldValue:
input_value_target = '''  // 3. Stage: input new value
  else if (ep.stage === 'input_value') {
    let isValid = false;
    let formattedVal = trimmed;
    const fKey = ep.field_key;
    const fName = ep.field_name;
    let oldVal = memberName;

    if (fKey === 'fullname' || fKey === 'name') {
      oldVal = checkCRM.member_name || memberName || 'Current Name';
      if (trimmed.length < 2) {
        fastOutput = `Please enter a valid ${fName} (at least 2 characters):`;
        isFastPath = true;
      } else {
        isValid = true;
        formattedVal = trimmed.replace(/[^a-zA-Z\\s@'./-]/g, '').trim();
      }
    } else if (fKey === 'state' || fKey === 'state_code') {
      oldVal = checkCRM.state || 'Current State';
      const resolved = resolveState(trimmed);
      if (!resolved) {
        fastOutput = `Please enter a valid Malaysian state (e.g. Selangor, KL, Johor, Penang, Perak):`;
        isFastPath = true;
      } else {
        isValid = true;
        formattedVal = resolved;
      }
    } else if (fKey.includes('pass') || fKey.includes('pin')) {
      oldVal = '******';
      if (trimmed.length < 6) {
        fastOutput = `${fName} must be at least 6 characters. Please try again:`;
        isFastPath = true;
      } else {
        ep.new_value = trimmed;
        ep.stage = 'input_password_confirm';
        fastOutput = `Please re-enter your new ${fName} to confirm:`;
        isFastPath = true;
      }
    } else {
      if (trimmed.length === 0) {
        fastOutput = `Please provide a value for ${fName}:`;
        isFastPath = true;
      } else {
        isValid = true;
        formattedVal = trimmed;
      }
    }

    if (isValid && ep.stage !== 'input_password_confirm') {
      ep.new_value = formattedVal;
      ep.stage = 'confirm';
      fastOutput = `You are updating your ${fName} from:\\n"${oldVal}" ➔ "${formattedVal}"\\n\\nType *CONFIRM* to proceed, or *CANCEL* to abort.`;
      isFastPath = true;
    }
  }'''

input_value_replacement = '''  // 3. Stage: input new value
  else if (ep.stage === 'input_value') {
    processFieldValue(trimmed, ep, checkCRM);
  }'''

assert input_value_target in code, "input_value_target not found!"
code = code.replace(input_value_target, input_value_replacement, 1)

# 5. In EDIT PROFILE TRIGGER: If user initiates with "change my name to Jimmy Palmer" when no active session existed!
trigger_target = '''  // EDIT PROFILE TRIGGER
  else if (isEditProfile && isMember) {
    session.edit_profile = { stage: 'select_field', field: null };
    session.ts = NOW;
    sd.sessions[phone] = session;
    const curName = checkCRM.member_name || memberName || 'Member';
    const curPhone = phone;
    const curBday = checkCRM.birthday || 'None';
    const curState = checkCRM.state || 'None';
    const curId = checkCRM.user_id || memberId || phone;

    const optList = getEditableFieldsPromptList();

    fastOutput = `Here is your current profile info:\\n\\n• *Name:* ${curName}\\n• *Phone:* +${curPhone}\\n• *Birthday:* ${curBday}\\n• *State:* ${curState}\\n• *Member ID:* #${curId}\\n\\nWhich field would you like to edit?\\n${optList}\\n\\n(Reply with one of the fields above)`;
    isFastPath = true;
  }'''

trigger_replacement = '''  // EDIT PROFILE TRIGGER
  else if (isEditProfile && isMember) {
    const directExt = directExtractedUpdate || tryExtractFieldAndValue(userText.trim());
    session.edit_profile = { stage: 'select_field', field: null };
    session.ts = NOW;
    sd.sessions[phone] = session;

    if (directExt) {
      const matchedField = matchProfileField(directExt.fieldStr);
      if (matchedField) {
        session.edit_profile.field_obj = matchedField;
        session.edit_profile.field_key = matchedField.key;
        session.edit_profile.field_name = matchedField.name;
        processFieldValue(directExt.valueStr, session.edit_profile, checkCRM);
      }
    }

    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;
      const optList = getEditableFieldsPromptList();

      fastOutput = `Here is your current profile info:\\n\\n• *Name:* ${curName}\\n• *Phone:* +${curPhone}\\n• *Birthday:* ${curBday}\\n• *State:* ${curState}\\n• *Member ID:* #${curId}\\n\\nWhich field would you like to edit?\\n${optList}\\n\\n(Reply with one of the fields above)`;
      isFastPath = true;
    }
  }'''

assert trigger_target in code, "trigger_target not found!"
code = code.replace(trigger_target, trigger_replacement, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code_current.js', 'w', encoding='utf-8') as f:
    f.write(code)

print("Successfully applied all direct-edit enhancements!")
