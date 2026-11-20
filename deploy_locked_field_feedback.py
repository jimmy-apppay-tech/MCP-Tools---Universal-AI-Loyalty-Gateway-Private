import requests
import json

API_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': API_KEY}

wf = requests.get(url, headers=headers).json()

# 1. Update Loyalty Agent system prompt
agent_node = next(n for n in wf['nodes'] if n['name'] == 'Loyalty Agent')
sm = agent_node['parameters']['options']['systemMessage']

old_inst = "- Locked fields (e.g. Birthday, Phone Number): If non-editable (`editable: 0`), inform customer that the field is locked in our system and cannot be changed online."
new_inst = "- Locked / Non-editable fields (e.g. Birthday, Phone Number): For account security, locked fields cannot be edited directly in chat. If a customer asks to change or update a locked field, kindly explain this and direct/refer them to our Customer Support / Feedback Form (Form #113) with the link:\n  \"For account security, your [Field Name] is protected and cannot be changed directly in chat. Please submit an official change request via our Customer Support / Feedback Form: https://oasis.member.app360.my/tabs/form/113 📝\""

if old_inst in sm:
    agent_node['parameters']['options']['systemMessage'] = sm.replace(old_inst, new_inst)
    print("1. Loyalty Agent prompt updated successfully!")
else:
    print("WARNING: old_inst not found in Loyalty Agent prompt!")

# 2. Update Unified Intent & Registration Classifier
clf_node = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf_node['parameters']['jsCode']

# Check how tryExtractFieldAndValue is defined
# We want tryExtractFieldAndValue to recognize locked fields as well, e.g. "birthday", "birth date", "phone", "contact", "mobile"
# Or detect direct request to change birthday/phone
old_tryExtract = """function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:i\\s+(?:want|would\\s+like)\\s+to\\s+|please\\s+)?(?:change|update|edit|set|tukar|kemaskini)\\s+(?:my\\s+)?(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s+(?:to|ke|jadi|as|=)\\s+(.+)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: m1[2].trim() };
  }
  const m2 = text.match(/^(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin)\\s*(?:to|ke|jadi|as|=|:)\\s+(.+)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: m2[2].trim() };
  }
  return null;
}"""

new_tryExtract = """function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:i\\s+(?:want|would\\s+like)\\s+to\\s+|please\\s+)?(?:change|update|edit|set|tukar|kemaskini)\\s+(?:my\\s+)?(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin|birthday|birth\\s*date|dob|phone|mobile|contact)\\s*(?:to|ke|jadi|as|=)?\\s*(.*)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: (m1[2] || '').trim() };
  }
  const m2 = text.match(/^(fullname|full\\s*name|name|nama|state|negeri|password|kata\\s*laluan|pass|pin|birthday|birth\\s*date|dob|phone|mobile|contact)\\s*(?:to|ke|jadi|as|=|:)?\\s*(.*)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: (m2[2] || '').trim() };
  }
  return null;
}"""

if old_tryExtract in code:
    code = code.replace(old_tryExtract, new_tryExtract)
    print("2a. tryExtractFieldAndValue updated to recognize locked fields!")
else:
    print("WARNING: old_tryExtract not matched!")

# Also update locked field reply when requested:
# In session.edit_profile when matchedLocked is found:
old_matchedLocked_1 = """      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        const topicId = (matchedLocked.name.toLowerCase().includes('birth')) ? "4" : "5";
        session.support_ticket = {
          stage: 'input_details',
          field: matchedLocked.name,
          topic_id: topicId,
          topic_name: `Change ${matchedLocked.name} Request`
        };
        session.ts = NOW;
        sd.sessions[phone] = session;
        fastOutput = `For account security, your *${matchedLocked.name}* is protected and requires a support ticket.\\n\\n📝 Please reply with your new *${matchedLocked.name}* (and any brief reason/detail).\\n\\n📎 _If you have supporting document or photo (e.g. IC / receipt), you can send it directly, or reply *None* to skip._`;
        isFastPath = true;
      }"""

new_matchedLocked_1 = """      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is a protected field and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 ${feedbackUrl} 📝\\n\\nOur support team will review and assist you with updating your account! 😊`;
        isFastPath = true;
      }"""

if old_matchedLocked_1 in code:
    code = code.replace(old_matchedLocked_1, new_matchedLocked_1)
    print("2b. session.edit_profile matchedLocked updated to refer to Feedback Form #113!")
else:
    print("WARNING: old_matchedLocked_1 not matched!")

# And when directExt has matchedLocked in edit profile trigger:
old_matchedLocked_2 = """    if (directExt) {
      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        const topicId = (matchedLocked.name.toLowerCase().includes('birth')) ? "4" : "5";
        const requestedVal = directExt.valueStr || '';
        if (requestedVal) {
          session.support_ticket = {
            stage: 'review_confirm',
            field: matchedLocked.name,
            topic_id: topicId,
            topic_name: `Change ${matchedLocked.name} Request`,
            details: `Request to change ${matchedLocked.name} to: ${requestedVal}`,
            attachment: null
          };
          session.ts = NOW;
          sd.sessions[phone] = session;
          fastOutput = `For account security, your *${matchedLocked.name}* is protected and requires a support ticket.\\n\\n📝 *Request Details:*\\n• *Field:* ${matchedLocked.name}\\n• *Requested New Value:* ${requestedVal}\\n\\n👉 Reply *CONFIRM* to submit this support ticket now (or *CANCEL* to discard).`;
          isFastPath = true;
        } else {
          session.support_ticket = {
            stage: 'input_details',
            field: matchedLocked.name,
            topic_id: topicId,
            topic_name: `Change ${matchedLocked.name} Request`
          };
          session.ts = NOW;
          sd.sessions[phone] = session;
          fastOutput = `For account security, your *${matchedLocked.name}* is protected and requires a support ticket.\\n\\n📝 Please reply with your new *${matchedLocked.name}* (and any brief reason/detail).\\n\\n📎 _If you have supporting document or photo (e.g. IC / receipt), you can send it directly, or reply *None* to skip._`;
          isFastPath = true;
        }
      }"""

new_matchedLocked_2 = """    if (directExt) {
      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is a protected field and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 ${feedbackUrl} 📝\\n\\nOur support team will review and assist you with updating your account! 😊`;
        isFastPath = true;
      }"""

if old_matchedLocked_2 in code:
    code = code.replace(old_matchedLocked_2, new_matchedLocked_2)
    print("2c. directExt matchedLocked updated to refer to Feedback Form #113!")
else:
    print("WARNING: old_matchedLocked_2 not matched!")

# Also check isFeedback handler:
old_feedback_handler = """  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    session.support_ticket = {
      stage: 'input_details',
      field: 'General Inquiry',
      topic_id: '0',
      topic_name: 'General Feedback & Support'
    };
    session.ts = NOW;
    sd.sessions[phone] = session;

    fastOutput = `💬 *${brandName} Customer Care & Support (Form #113)*\\n\\nWe're here to help! Please tell us your question, feedback, or outlet experience:\\n\\n📎 _You can also attach a photo/receipt, or reply *Cancel* to exit._`;
    isFastPath = true;
  }"""

new_feedback_handler = """  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
    fastOutput = `💬 *${brandName} Customer Care & Feedback*\\n\\nYour feedback helps us serve you better! Whether you have compliments, outlet suggestions, service feedback, or account change inquiries:\\n\\n👉 *Customer Support / Feedback Form (Form #113):*\\n${feedbackUrl} 📝\\n\\n• Attached photos & receipts supported 📸\\n• Tracked by our Customer Care Team 🛡️\\n\\nOur team reviews all submissions within 1-2 business days. Thank you for helping us improve! 😊`;
    isFastPath = true;
  }"""

if old_feedback_handler in code:
    code = code.replace(old_feedback_handler, new_feedback_handler)
    print("2d. isFeedback handler updated to provide direct Form #113 link!")
else:
    print("WARNING: old_feedback_handler not matched!")

clf_node['parameters']['jsCode'] = code

# Save payload and PUT to n8n
payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

res = requests.put(url, headers=headers, json=payload)
print('PUT workflow response code:', res.status_code)
if res.status_code != 200:
    print('Response:', res.text)
else:
    print('Successfully deployed updated workflow to n8n!')
