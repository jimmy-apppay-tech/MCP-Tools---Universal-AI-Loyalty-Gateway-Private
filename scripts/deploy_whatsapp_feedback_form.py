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

old_agent_rule = """- Locked / Non-editable fields (e.g. Birthday, Phone Number): For account security, locked fields cannot be edited directly in chat. If a customer asks to change or update a locked field, kindly explain this and direct/refer them to our Customer Support / Feedback Form (Form #113) with the link:
  "For account security, your [Field Name] is protected and cannot be changed directly in chat. Please submit an official change request via our Customer Support / Feedback Form: https://oasis.member.app360.my/tabs/form/113 📝\""""

new_agent_rule = """- Locked / Non-editable fields (e.g. Birthday, Phone Number): For account security, locked fields cannot be edited directly in chat settings. If a customer asks to change or update a locked field, explain that it requires an official support request and prompt them:
  "For account security, your [Field Name] is protected and cannot be changed directly in your profile settings. Would you like to submit an official change request to our Customer Care team? Reply 'Change [Field Name]' or 'Feedback' to start! 📝\""""

if old_agent_rule in sm:
    agent_node['parameters']['options']['systemMessage'] = sm.replace(old_agent_rule, new_agent_rule)
    print("1. Updated Loyalty Agent systemMessage successfully!")
else:
    print("Warning: old_agent_rule not found in Loyalty Agent prompt!")

# ---------------------------------------------------------------------------
# 2. Update Unified Intent & Registration Classifier
# ---------------------------------------------------------------------------
clf_node = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf_node['parameters']['jsCode']

# Replace the support ticket state machine with interactive quick buttons
old_st_block = """// ----------------------------------------------------------------------------
// SUPPORT TICKET STATE MACHINE (Option B: Form #113 In-Chat)
// ----------------------------------------------------------------------------
if (session.support_ticket) {
  session.ts = NOW;
  const st = session.support_ticket;
  const trimmed = userText.trim();

  // Check cancel
  if (CANCEL.test(trimmed)) {
    delete sd.sessions[phone];
    fastOutput = `Support ticket cancelled. Let me know if you need anything else! 😊`;
    isFastPath = true;
  }
  // Stage 1: Input details or photo
  else if (st.stage === 'input_details') {
    let detailsText = trimmed;
    let attachmentUrl = null;

    if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      detailsText = `Attachment uploaded via WhatsApp by customer.`;
      attachmentUrl = ext.mediaUrl || null;
    } else if (/^(?:none|no|tiada|skip|tak ada|xde)$/i.test(trimmed)) {
      detailsText = `Request for ${st.field} update submitted by customer.`;
    }

    st.details = detailsText;
    st.attachment = attachmentUrl;
    st.stage = 'review_confirm';
    sd.sessions[phone] = session;

    const attachLabel = attachmentUrl ? '1 Photo attached 📸' : 'None';
    fastOutput = `📝 *Summary of Support Request (Form #113):*\\n\\n• *Topic:* ${st.topic_name}\\n• *Details:* ${detailsText}\\n• *Attachment:* ${attachLabel}\\n\\n👉 Reply *CONFIRM* to submit this ticket to our team!\\n(Or reply *CANCEL* to discard).`;
    isFastPath = true;
  }
  // Stage 2: Final review & confirmation
  else if (st.stage === 'review_confirm') {
    if (CONFIRM.test(trimmed) || /^(?:yes|confirm|proceed|ok|okay|ya|submit)$/i.test(trimmed)) {
      isRegistrationSubmission = true;
      registrationData = {
        action: 'submit_ticket',
        topic_id: st.topic_id || '0',
        message: st.details || `Customer ticket for ${st.field}`,
        email: checkCRM.email || '',
        attachment_url: st.attachment || null,
        user_id: checkCRM.user_id || memberId || phone,
        sender_phone: phone
      };
      delete sd.sessions[phone];
      fastOutput = `Submitting your support ticket to our care team... ⏳`;
      isFastPath = true;
    } else if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      st.attachment = ext.mediaUrl || null;
      sd.sessions[phone] = session;
      fastOutput = `📸 Attachment updated!\\n\\n• *Topic:* ${st.topic_name}\\n• *Details:* ${st.details}\\n• *Attachment:* 1 Photo attached 📸\\n\\n👉 Reply *CONFIRM* to submit ticket, or *CANCEL* to discard.`;
      isFastPath = true;
    } else {
      fastOutput = `Please reply *CONFIRM* to submit your support ticket, or *CANCEL* to discard. 😊`;
      isFastPath = true;
    }
  }

  if (!isRegistrationSubmission && sd.sessions[phone]) {
    sd.sessions[phone] = session;
  }
}"""

new_st_block = """// ----------------------------------------------------------------------------
// SUPPORT TICKET STATE MACHINE (Option B: Form #113 In-Chat with Quick Buttons)
// ----------------------------------------------------------------------------
if (session.support_ticket) {
  session.ts = NOW;
  const st = session.support_ticket;
  const trimmed = userText.trim();

  // 1. Check for cancel
  if (interactiveId === 'btn_ticket_cancel' || CANCEL.test(trimmed)) {
    delete sd.sessions[phone];
    fastOutput = `Support request cancelled. Let me know if you need anything else! 😊`;
    isFastPath = true;
  }
  // 2. Stage: User initiated or clicked button to start ticket
  else if (interactiveId === 'btn_start_ticket' || (st.stage === 'prompt_start')) {
    st.stage = 'input_details';
    sd.sessions[phone] = session;

    if (st.field && st.field.toLowerCase().includes('birth')) {
      fastOutput = `📝 *Customer Support & Feedback (Form #113)*\\n\\nPlease reply with your *new birth date* (e.g. DD/MM/YYYY) and any brief note/reason for updating it:\\n\\n(Or reply *Cancel* to exit).`;
    } else if (st.field && (st.field.toLowerCase().includes('phone') || st.field.toLowerCase().includes('mobile'))) {
      fastOutput = `📝 *Customer Support & Feedback (Form #113)*\\n\\nPlease reply with your *new mobile number* (e.g. +60123456789) and reason for updating it:\\n\\n(Or reply *Cancel* to exit).`;
    } else {
      fastOutput = `📝 *Customer Support & Feedback (Form #113)*\\n\\nPlease describe your inquiry, feedback, or requested change in detail:\\n\\n(Or reply *Cancel* to exit).`;
    }
    isFastPath = true;
  }
  // 3. Stage: Input details
  else if (st.stage === 'input_details') {
    let detailsText = trimmed;
    let attachmentUrl = null;

    if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      detailsText = `Attachment uploaded via WhatsApp.`;
      attachmentUrl = ext.mediaUrl || null;
    }

    st.details = detailsText;
    st.attachment = attachmentUrl;
    st.stage = 'input_attachment';
    sd.sessions[phone] = session;

    const askAttachText = `Got it! 👍\\n\\n📎 *Attachment (Optional):*\\nWould you like to attach a supporting photo or document (such as IC or receipt)?\\n\\n• Send a photo directly in chat 📸\\n• Or tap *Skip Attachment* to proceed.`;
    
    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: askAttachText },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_ticket_skip_attach', title: 'Skip Attachment ⏩' } },
            { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = askAttachText;
    isFastPath = true;
  }
  // 4. Stage: Input Attachment or Skip
  else if (st.stage === 'input_attachment') {
    let attachmentUrl = st.attachment || null;
    if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      attachmentUrl = ext.mediaUrl || null;
      st.attachment = attachmentUrl;
    } else if (interactiveId === 'btn_ticket_skip_attach' || /^(?:none|no|tiada|skip|tak ada|xde|langkau)$/i.test(trimmed)) {
      st.attachment = null;
    }

    st.stage = 'review_confirm';
    sd.sessions[phone] = session;

    const attachLabel = st.attachment ? '1 Photo attached 📸' : 'None';
    const summaryText = `📋 *Support Request Summary (Form #113):*\\n\\n• *Topic:* ${st.topic_name}\\n• *Details:* ${st.details}\\n• *Attachment:* ${attachLabel}\\n\\nPlease confirm below to submit to our Customer Care team:`;

    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: summaryText },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_ticket_confirm', title: 'Confirm Submit ✅' } },
            { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = summaryText;
    isFastPath = true;
  }
  // 5. Stage: Review and Final Submission Gate
  else if (st.stage === 'review_confirm') {
    if (interactiveId === 'btn_ticket_confirm' || CONFIRM.test(trimmed) || /^(?:yes|confirm|proceed|ok|okay|ya|submit)$/i.test(trimmed)) {
      isRegistrationSubmission = true;
      registrationData = {
        action: 'submit_ticket',
        topic_id: st.topic_id || '0',
        message: st.details || `Customer ticket for ${st.field}`,
        email: checkCRM.email || '',
        attachment_url: st.attachment || null,
        user_id: checkCRM.user_id || memberId || phone,
        sender_phone: phone
      };
      delete sd.sessions[phone];
      fastOutput = `Submitting your support request to our Customer Care team... ⏳`;
      isFastPath = true;
    } else if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      st.attachment = ext.mediaUrl || null;
      sd.sessions[phone] = session;
      fastOutput = `📸 Attachment updated! Tap *Confirm Submit* to proceed.`;
      isFastPath = true;
    } else {
      fastOutput = `Please tap *Confirm Submit* to send your request, or *Cancel* to discard. 😊`;
      isFastPath = true;
    }
  }

  if (!isRegistrationSubmission && sd.sessions[phone]) {
    sd.sessions[phone] = session;
  }

  return {
    json: {
      is_fast_path: isFastPath,
      isFastPath: isFastPath,
      isInteractiveMenu: Boolean(typeof isInteractiveMenu !== 'undefined' && isInteractiveMenu),
      interactiveMenuPayload: (typeof interactiveMenuPayload !== 'undefined' ? interactiveMenuPayload : null),
      interactiveItems: (typeof session !== 'undefined' && session.interactive_items ? session.interactive_items : null),
      fastOutput: fastOutput,
      output: fastOutput,
      text: fastOutput,
      has_media: hasMedia,
      hasMedia: hasMedia,
      media_url: mediaUrl,
      mediaUrl: mediaUrl,
      isRegistrationSubmission,
      registrationData,
      phone,
      memberName,
      isMember,
      isGuest
    }
  };
}"""

if old_st_block in code:
    code = code.replace(old_st_block, new_st_block)
    print("2a. Replaced support_ticket state machine successfully!")
else:
    print("Warning: old_st_block not found in classifier code!")

# Update matchedLocked in directExt to show quick button
old_direct_locked = """    if (directExt) {
      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is a protected field and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 ${feedbackUrl} 📝\\n\\nOur support team will review and assist you with updating your account! 😊`;
        isFastPath = true;
      }"""

new_direct_locked = """    if (directExt) {
      const matchedLocked = matchLockedField(directExt.fieldStr);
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

if old_direct_locked in code:
    code = code.replace(old_direct_locked, new_direct_locked)
    print("2b. Updated directExt matchedLocked with Quick Buttons!")
else:
    print("Warning: old_direct_locked not found in classifier code!")

# Update matchedLocked in session.edit_profile select_field stage
old_select_locked = """      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
        delete sd.sessions[phone];
        fastOutput = `For account security, your *${matchedLocked.name}* is a protected field and cannot be changed directly in chat.\\n\\nPlease submit an official change request via our Customer Support / Feedback Form:\\n👉 ${feedbackUrl} 📝\\n\\nOur support team will review and assist you with updating your account! 😊`;
        isFastPath = true;
      }"""

new_select_locked = """      const matchedLocked = matchLockedField(trimmed);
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

if old_select_locked in code:
    code = code.replace(old_select_locked, new_select_locked)
    print("2c. Updated select_field matchedLocked with Quick Buttons!")
else:
    print("Warning: old_select_locked not found in classifier code!")

# Update isFeedback handler with quick button
old_feedback_intent = """  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
    fastOutput = `💬 *${brandName} Customer Care & Feedback*\\n\\nYour feedback helps us serve you better! Whether you have compliments, outlet suggestions, service feedback, or account change inquiries:\\n\\n👉 *Customer Support / Feedback Form (Form #113):*\\n${feedbackUrl} 📝\\n\\n• Attached photos & receipts supported 📸\\n• Tracked by our Customer Care Team 🛡️\\n\\nOur team reviews all submissions within 1-2 business days. Thank you for helping us improve! 😊`;
    isFastPath = true;
  }"""

new_feedback_intent = """  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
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

if old_feedback_intent in code:
    code = code.replace(old_feedback_intent, new_feedback_intent)
    print("2d. Updated isFeedback intent with Quick Buttons!")
else:
    print("Warning: old_feedback_intent not found in classifier code!")

clf_node['parameters']['jsCode'] = code

# ---------------------------------------------------------------------------
# 3. Update Direct Register CRM Member node to handle submit_ticket directly
# ---------------------------------------------------------------------------
for n in wf['nodes']:
    if n['name'] == 'Direct Register CRM Member':
        n['name'] = 'Direct CRM Action Router'
        n['type'] = 'n8n-nodes-base.code'
        n['typeVersion'] = 2
        n['parameters'] = {
            'jsCode': """const crypto = require('crypto');

function generateCrmToken(path, apiKey) {
  const me = Math.floor(Date.now() / 1000) + 14400;
  const hexTime = me.toString(16);
  const de = Math.floor(Math.random() * 0xFFFFFFFF).toString(16);
  const ne = crypto.createHash('sha1').update(de + apiKey).digest('hex');
  const He = crypto.createHash('sha1').update(path + apiKey).digest('hex');
  const tokenMiddle = crypto.createHash('sha256').update(He + ne + hexTime + apiKey).digest('hex');
  return ne + tokenMiddle + hexTime;
}

const regData = $json.registrationData || {};
const action = regData.action || 'register';
const senderPhone = $json.phone || $('Extract Dynamic User').item?.json?.senderPhone || '';
const gatewayUrl = $('Extract Dynamic User').item?.json?.gatewayUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/mcp_runner';

if (action === 'submit_ticket') {
  const apiKey = 'mMxHtkx6PP7qSzRpEExlmNLeVUJNel4iaCJpEjHguSU=';
  const licenseKey = '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274';
  const path = 'user/form/submit/113';
  const token = generateCrmToken(path, apiKey);

  const phone = String(regData.sender_phone || senderPhone || '').trim();
  const email = String(regData.email || '').trim();
  const topicId = String(regData.topic_id || '0');
  const messageText = String(regData.message || 'Support ticket from customer').trim();
  const attachmentUrl = regData.attachment_url || null;

  const params = new URLSearchParams();
  params.append('column_ids[]', '6360');
  params.append('values[]', phone);
  params.append('column_ids[]', '6361');
  params.append('values[]', email);
  params.append('column_ids[]', '6362');
  params.append('values[]', topicId);
  params.append('column_ids[]', '6363');
  params.append('values[]', messageText);

  if (attachmentUrl) {
    params.append('column_ids[]', '6364');
    params.append('values[]', attachmentUrl);
  }

  const url = `https://oasis.crm.app360.my/${path}?${params.toString()}`;

  try {
    const res = await this.helpers.httpRequest({
      method: 'GET',
      url: url,
      headers: {
        'license_key': licenseKey,
        'apikey': token,
        'token': token,
        'platform': 'web',
        'App-Version': '4.4.23',
        'User-Agent': 'Mozilla/5.0'
      },
      json: true,
      timeout: 15000
    });

    return [{
      json: {
        status: (res && res.code === '000') ? 'success' : 'error',
        action: 'submit_ticket',
        form_id: 113,
        topic_id: topicId,
        phone: phone,
        crm_response: res,
        message: res?.result || res?.message || 'Support ticket processed.'
      }
    }];
  } catch (err) {
    return [{
      json: {
        status: 'error',
        action: 'submit_ticket',
        form_id: 113,
        message: err.message
      }
    }];
  }
} else {
  // Delegate normal member registration to gateway mcp_runner
  try {
    const payload = {
      tool: 'manage_member_account',
      nodeSource: 'direct_registration',
      action: 'register',
      args: Object.assign({}, regData, { sender_phone: senderPhone })
    };

    const res = await this.helpers.httpRequest({
      method: 'POST',
      url: gatewayUrl,
      body: payload,
      json: true,
      timeout: 20000
    });

    return [{ json: res }];
  } catch (err) {
    return [{
      json: {
        status: 'error',
        action: 'register',
        message: err.message
      }
    }];
  }
}"""
        }
        print("3. Updated Direct Register CRM Member to Direct CRM Action Router successfully!")

# Update connection names if necessary
for node_name, conn_dict in wf['connections'].items():
    for conn_type, conn_lists in conn_dict.items():
        for conn_list in conn_lists:
            for conn_item in conn_list:
                if conn_item.get('node') == 'Direct Register CRM Member':
                    conn_item['node'] = 'Direct CRM Action Router'

# PUT updated workflow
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
    print('ALL UPDATES SUCCESSFULLY DEPLOYED TO N8N!')
