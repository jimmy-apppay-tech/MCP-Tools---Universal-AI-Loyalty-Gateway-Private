import requests

API_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': API_KEY}
wf = requests.get(url, headers=headers).json()
clf_node = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf_node['parameters']['jsCode']

target = """    if (directExt) {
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
          fastOutput = `I have drafted an official request to update your *${matchedLocked.name}*:\\n\\n• *Field:* ${matchedLocked.name}\\n• *Requested Update:* ${requestedVal}\\n• *Attachment:* None\\n\\nReply *CONFIRM* to submit this ticket to our support team, or send a supporting photo/document now (or *CANCEL* to discard).`;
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
      } else {
        const matchedField = matchProfileField(directExt.fieldStr);
        if (matchedField) {
          session.edit_profile.field_obj = matchedField;
          session.edit_profile.field_key = matchedField.key;
          session.edit_profile.field_name = matchedField.name;
          processFieldValue(directExt.valueStr, session.edit_profile, checkCRM);
        }
      }
    }"""

replacement = """    if (directExt) {
      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is a protected field and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 ${feedbackUrl} 📝\\n\\nOur support team will review and assist you with updating your account! 😊`;
        isFastPath = true;
      } else {
        const matchedField = matchProfileField(directExt.fieldStr);
        if (matchedField) {
          session.edit_profile.field_obj = matchedField;
          session.edit_profile.field_key = matchedField.key;
          session.edit_profile.field_name = matchedField.name;
          processFieldValue(directExt.valueStr, session.edit_profile, checkCRM);
        }
      }
    }"""

if target in code:
    code = code.replace(target, replacement)
    clf_node['parameters']['jsCode'] = code
    payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    res = requests.put(url, headers=headers, json=payload)
    print('Replaced directExt matchedLocked successfully, status:', res.status_code)
else:
    print('Target not found in code!')
