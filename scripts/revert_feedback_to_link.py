import requests
import json

API_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': API_KEY}
wf = requests.get(url, headers=headers).json()

# ---------------------------------------------------------------------------
# 1. Update Loyalty Agent systemMessage
# ---------------------------------------------------------------------------
agent_node = next(n for n in wf['nodes'] if n['name'] == 'Loyalty Agent')
sm = agent_node['parameters']['options']['systemMessage']

current_agent_rule = """- Locked / Non-editable fields (e.g. Birthday, Phone Number): For account security, locked fields cannot be edited directly in chat settings. If a customer asks to change or update a locked field, explain that it requires an official support request and prompt them:
  "For account security, your [Field Name] is protected and cannot be changed directly in your profile settings. Would you like to submit an official change request to our Customer Care team? Reply 'Change [Field Name]' or 'Feedback' to start! 📝\""""

link_agent_rule = """- Locked / Non-editable fields (e.g. Birthday, Phone Number): For account security, locked fields cannot be edited directly in chat. If a customer asks to change or update a locked field, kindly explain this and direct/refer them to our Customer Support / Feedback Form (Form #113) with the link:
  "For account security, your [Field Name] is protected and cannot be changed directly in chat. Please submit an official change request via our Customer Support / Feedback Form: https://oasis.member.app360.my/tabs/form/113 📝\""""

if current_agent_rule in sm:
    agent_node['parameters']['options']['systemMessage'] = sm.replace(current_agent_rule, link_agent_rule)
    print("1. Updated Loyalty Agent systemMessage to direct form link!")
else:
    print("Loyalty Agent rule already set or not matched exactly.")

# ---------------------------------------------------------------------------
# 2. Update Unified Intent & Registration Classifier
# ---------------------------------------------------------------------------
clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

# Target 1: directExt locked field match (around line 2045)
old_direct_locked = """      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        const topicId = (matchedLocked.name.toLowerCase().includes('birth')) ? "4" : "5";
        session.support_ticket = {
          stage: 'prompt_start',
          field: matchedLocked.name,
          topic_id: topicId,
          topic_name: `Change ${matchedLocked.name} Request`
        };
        session.ts = NOW;
        sd.sessions[phone] = session;

        const promptText = `For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in your profile settings.\\n\\nWould you like to submit an official request to our Customer Care team via our *Feedback Form (Form #113)*?`;
        
        isInteractiveMenu = true;
        interactiveMenuPayload = {
          messaging_product: 'whatsapp',
          recipient_type: 'individual',
          type: 'interactive',
          interactive: {
            type: 'button',
            body: { text: promptText },
            action: {
              buttons: [
                { type: 'reply', reply: { id: 'btn_start_ticket', title: 'Feedback Form 📝' } },
                { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
              ]
            }
          }
        };
        session.interactive_items = [interactiveMenuPayload];
        fastOutput = promptText;
        isFastPath = true;
      }"""

new_direct_locked = """      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 https://oasis.member.app360.my/tabs/form/113 📝`;
        isFastPath = true;
      }"""

# Target 2: ep.stage === 'select_field' locked field match (around line 1059)
old_select_locked = """      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        const topicId = (matchedLocked.name.toLowerCase().includes('birth')) ? "4" : "5";
        session.support_ticket = {
          stage: 'prompt_start',
          field: matchedLocked.name,
          topic_id: topicId,
          topic_name: `Change ${matchedLocked.name} Request`
        };
        session.ts = NOW;
        sd.sessions[phone] = session;

        const promptText = `For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in your profile settings.\\n\\nWould you like to submit an official request to our Customer Care team via our *Feedback Form (Form #113)*?`;

        isInteractiveMenu = true;
        interactiveMenuPayload = {
          messaging_product: 'whatsapp',
          recipient_type: 'individual',
          type: 'interactive',
          interactive: {
            type: 'button',
            body: { text: promptText },
            action: {
              buttons: [
                { type: 'reply', reply: { id: 'btn_start_ticket', title: 'Feedback Form 📝' } },
                { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
              ]
            }
          }
        };
        session.interactive_items = [interactiveMenuPayload];
        fastOutput = promptText;
        isFastPath = true;
      }"""

new_select_locked = """      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 https://oasis.member.app360.my/tabs/form/113 📝`;
        isFastPath = true;
      }"""

# Target 3: isFeedback handler (around line 2155)
old_feedback_block = """  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    session.support_ticket = {
      stage: 'prompt_start',
      field: 'General Feedback',
      topic_id: '0',
      topic_name: 'Customer Support & Feedback'
    };
    session.ts = NOW;
    sd.sessions[phone] = session;

    const fbPrompt = `💬 *${brandName} Customer Care & Support (Form #113)*\\n\\nYour feedback helps us serve you better! You can submit service feedback, store experience, compliments, or account change requests directly here in WhatsApp.\\n\\nTap below to start:`;

    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: fbPrompt },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_start_ticket', title: 'Feedback Form 📝' } },
            { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = fbPrompt;
    isFastPath = true;
  }"""

new_feedback_block = """  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    delete sd.sessions[phone];
    fastOutput = `💬 *${brandName} Customer Support & Feedback*\\n\\nWe'd love to hear from you! Please share your feedback, complaints, or account change requests via our official form:\\n👉 https://oasis.member.app360.my/tabs/form/113 📝`;
    isFastPath = true;
  }"""

replaced_count = 0
if old_direct_locked in code:
    code = code.replace(old_direct_locked, new_direct_locked)
    replaced_count += 1
    print("2a. Replaced old_direct_locked with direct link!")
else:
    print("Warning: old_direct_locked not found!")

if old_select_locked in code:
    code = code.replace(old_select_locked, new_select_locked)
    replaced_count += 1
    print("2b. Replaced old_select_locked with direct link!")
else:
    print("Warning: old_select_locked not found!")

if old_feedback_block in code:
    code = code.replace(old_feedback_block, new_feedback_block)
    replaced_count += 1
    print("2c. Replaced old_feedback_block with direct link!")
else:
    print("Warning: old_feedback_block not found!")

clf['parameters']['jsCode'] = code

# ---------------------------------------------------------------------------
# 3. Deploy updated workflow to n8n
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
    print("Workflow qbs6EG2nSNfcB4w2 successfully updated and deployed!")
else:
    print("Deploy failed:", put_res.text[:500])
