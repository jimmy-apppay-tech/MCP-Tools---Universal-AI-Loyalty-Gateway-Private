// ============================================================================
// Robust Media, Structured JSON, Bubble Splitter & Secure WhatsApp Formatter v25
// Absolute Zero-Empty Guard & Direct Registration / Profile Update Handler
// ============================================================================

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const checkCRM = $('Check Member In CRM')?.item?.json || $('Check Member In CRM')?.first?.()?.json || {};
const brandName = checkCRM.brand_name || 'our store';
const verifiedPhone = String($json.phone || $json.contact || ext.senderPhone || checkCRM.contact || '').replace(/\D/g, '');

// ----------------------------------------------------------------------------
// ----------------------------------------------------------------------------
// 10. Direct handling of Phone Availability Check response during registration
// ----------------------------------------------------------------------------
let phoneCheckInput = {};
try {
  phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};
} catch (_e) {
  phoneCheckInput = {};
}
const isFromPhoneCheck = ($json.nodeSource === 'phone_check_action') || 
                         ($json.is_available !== undefined && phoneCheckInput.isPhoneAvailabilityCheck === true) ||
                         (phoneCheckInput.isPhoneAvailabilityCheck === true && Boolean(phoneCheckInput.phoneToCheck));
if (isFromPhoneCheck) {
  const isAvailable = ($json.status === 'available') || ($json.is_available === true);
  const checkedPhone = String($json.phoneToCheck || phoneCheckInput.phoneToCheck || $json.contact || '').trim();
  const staticData = $getWorkflowStaticData('global');
  staticData.sessions = staticData.sessions || {};
  const currentSession = staticData.sessions[verifiedPhone];

  if (!isAvailable) {
    // Phone is ALREADY registered in CRM! Rollback the phone step in the session!
    if (currentSession && currentSession.reg_data) {
      delete currentSession.reg_data.contact;
      delete currentSession.reg_data.phone;
      delete currentSession.reg_data.mobile;
      // Keep user on the phone prompt step so they can provide another number
      currentSession.reg_field_idx = 1;
      currentSession.reg_step = 'contact';
    }
    
    const duplicateMsg = `Notice: The phone number *+${checkedPhone}* is already registered to an existing member account! 😊\n\nIf this is your account, you can simply use it at our stores.\n\nTo continue signing up with a different number, please enter it now (or reply *cancel* to abort).`;
    return { has_media: false, media_url: null, caption: duplicateMsg, text: duplicateMsg, output: duplicateMsg };
  } else {
    // Phone is available! Output the next field prompt smoothly!
    const nextPrompt = $json.nextFieldPrompt || phoneCheckInput.nextFieldPrompt || 'Awesome, using this number! 👍\n\nQuick one — are you *Male* or *Female*?';
    return { has_media: false, media_url: null, caption: nextPrompt, text: nextPrompt, output: nextPrompt };
  }
}

// 1a. Direct handling of Profile Update response
// ----------------------------------------------------------------------------
// ----------------------------------------------------------------------------
// Support Ticket / Feedback (Form #113) Direct Handler
// ----------------------------------------------------------------------------
const isFromSupportTicket = ($json.action === 'submit_ticket') ||
                            ($json.form_id === 113) ||
                            ($json.topic_id !== undefined && $json.crm_response !== undefined);

if (isFromSupportTicket) {
  const isSuccess = ($json.status === 'success') || ($json.crm_response && $json.crm_response.code === '000');
  if (isSuccess) {
    const successMsg = `✅ *Support Ticket Logged! (Form #113)*\n\n` +
      `Thank you for reaching out! We've received your submission and our team is looking into it.\n\n` +
      `🛡️ *Status:* Under Review\n` +
      `📞 *Mobile:* +${verifiedPhone}\n\n` +
      `Our Customer Care team will review and update your account shortly. Have a great day! 😊\n\n` +
      `_💡 Reply *Menu* anytime to explore all options._`;
    return { has_media: false, media_url: null, caption: successMsg, text: successMsg, output: successMsg };
  } else {
    const failMsg = `Notice: ${$json.message || 'Support ticket could not be submitted at this time. Please try again shortly.'}`;
    return { has_media: false, media_url: null, caption: failMsg, text: failMsg, output: failMsg };
  }
}

const isFromProfileUpdate = ($json.action === 'update_profile') ||
                            ($json.updated_profile !== undefined) ||
                            ($json.latest_profile !== undefined) ||
                            ($json.message && typeof $json.message === 'string' && $json.message.includes('Profile updated'));

if (isFromProfileUpdate) {
  const isSuccess = ($json.status === 'success') || ($json.crm_response && $json.crm_response.code === '000');
  if (isSuccess) {
    const prof = $json.latest_profile || $json.updated_profile || {};
    const updatedName = prof.fullname || checkCRM.member_name || 'Member';
    const updatedPhone = prof.contact || verifiedPhone || checkCRM.contact || '';
    const updatedBday = prof.birthday || checkCRM.birthday || 'None';
    const updatedState = prof.state || checkCRM.state || 'None';
    const updatedId = prof.id || $json.user_id || checkCRM.user_id || '';

    const successMsg = `Your profile has been updated successfully! ✨\n\nUpdated Profile:\n• *Name:* ${updatedName}\n• *Phone:* +${updatedPhone}\n• *Birthday:* ${updatedBday}\n• *State:* ${updatedState}\n• *Member ID:* #${updatedId}\n\n_💡 Reply *Menu* anytime to explore all options._`;
    return { has_media: false, media_url: null, caption: successMsg, text: successMsg, output: successMsg };
  } else {
    const failMsg = `Notice: ${$json.message || 'Profile could not be updated at this time. Please try again.'}`;
    return { has_media: false, media_url: null, caption: failMsg, text: failMsg, output: failMsg };
  }
}

// ----------------------------------------------------------------------------
// 1b. Direct handling of Direct Register CRM Member response
// ----------------------------------------------------------------------------
let regInputCheck = {};
try {
  regInputCheck = $('Direct Register CRM Member')?.item?.json || {};
} catch (_e) {
  regInputCheck = {};
}

const isFromDirectRegister = ($json.action === 'register') ||
                             ($json.nodeSource === 'direct_registration') ||
                             ($json.nodeSource === 'direct_crm_action') ||
                             ($json.user_id !== undefined && $json.status === 'success') ||
                             ($json.crm_response !== undefined) ||
                             (regInputCheck.status !== undefined || regInputCheck.error !== undefined);

if (isFromDirectRegister) {
  const isSuccess = ($json.status === 'success') ||
                    ($json.status === 'registered') ||
                    ($json.crm_response && $json.crm_response.code === '000') ||
                    ($json.crm_response && $json.crm_response.status === 'success') ||
                    ($json.crm_response && $json.crm_response.user_id) ||
                    ($json.data && $json.data.customer_id);

  if (isSuccess) {
    const memberName = $json.member_name || $json.data?.first_name || $json.data?.name || 'Member';
    const memberId = $json.user_id || $json.data?.customer_id || $json.crm_response?.user_id || '';
    const registeredContact = $json.contact || verifiedPhone;
    
    const cleanGatewayOrigin = gatewayBaseUrl.replace(/\/+$/, '');
    const qrMediaUrl = `${cleanGatewayOrigin}/api/v2/member_qr/${registeredContact}_${Date.now()}.png`;

    const successMsg = `Welcome to ${brandName}, ${memberName}.\n\nYour membership account is now active. ✨` +
      (memberId ? `\n• Member ID: #${memberId}` : '') +
      `\n• Phone: +${registeredContact}\n\n` +
      `You can show this member card at our counter to start earning points and enjoying member rewards.\n\n` +
      `Reply *Menu* anytime to view your rewards and account details.`;

    return {
      has_media: true,
      media_url: qrMediaUrl,
      caption: successMsg,
      text: successMsg,
      output: successMsg
    };
  } else {
    let rawMsg = String($json.message || $json.error?.message || regInputCheck.message || '').trim();
    let friendlyExplanation = '';

    const lower = rawMsg.toLowerCase();
    if (lower.includes('phone') && (lower.includes('used') || lower.includes('exist') || lower.includes('already') || lower.includes('taken'))) {
      friendlyExplanation = `This phone number (+${verifiedPhone}) is already registered to an existing member account! 📱\n\nIf this is your account, you can simply reply *Menu* to view your pass and balance.\n\nTo sign up with a different phone number, reply *Sign up* anytime.`;
    } else if (lower.includes('password') && lower.includes('match')) {
      friendlyExplanation = `The passwords did not match. ⚠️\n\nPlease reply *Sign up* to set up your account.`;
    } else if (lower.includes('password') && (lower.includes('short') || lower.includes('least') || lower.includes('character') || lower.includes('min'))) {
      friendlyExplanation = `Your password was a bit too short for our system rules. 🔒\n\nPlease reply *Sign up* with a password that has at least 6 characters.`;
    } else if (lower.includes('timeout') || lower.includes('network') || lower.includes('unavailable') || lower.includes('500') || lower.includes('server')) {
      friendlyExplanation = `Our store rewards system took a moment too long to respond. Your details were safely preserved — please reply *CONFIRM* to try again!`;
    } else {
      friendlyExplanation = `We could not complete your registration at this time: ${rawMsg || 'System connection busy'}.\n\nPlease reply *Sign up* to try again, or contact our team if you need assistance.`;
    }

    return { has_media: false, media_url: null, caption: friendlyExplanation, text: friendlyExplanation, output: friendlyExplanation };
  }
}
// 2. Normal output handling
// ----------------------------------------------------------------------------
let rawOutput = $json.output || $json.text || $json.fastOutput || $json.message || '';
const hasError = !!$json.error || ($json.status && $json.status === 'error');

let textStr = String(rawOutput || '').trim();
if (textStr.startsWith('{') && textStr.endsWith('}')) {
  try {
    const parsedObj = JSON.parse(textStr);
    textStr = parsedObj.message || parsedObj.caption || parsedObj.text || textStr;
  } catch (e) {}
}

const maxCaptionLen = 4000;

function sanitizeMediaUrl(url) {
  if (!url) return null;
  url = String(url).trim();
  if (url.includes('..') || /%2e|%2f|%5c|\\/i.test(url)) return null;
  const urlMatch = url.match(/^(https?:\/\/[^\/?#]+)([^?#]*)/i);
  if (!urlMatch) return null;
  const mediaOrigin = urlMatch[1].toLowerCase();
  const mediaPath = urlMatch[2];
  const cleanGatewayOrigin = String(gatewayBaseUrl).trim().replace(/\/+$/, '').toLowerCase();
  
  if (mediaOrigin === cleanGatewayOrigin || mediaOrigin.includes('onrender.com')) {
    const ALLOWED_MEMBER_REGEX = /^\/api\/(?:v2\/)?(?:member_qr|stamp_card|voucher_photo|voucher_card|voucher_pass)\/(\d{8,15})(?:_[a-zA-Z0-9_]+)?\.(?:png|jpg)$/i;
    const pathMatch = mediaPath.match(ALLOWED_MEMBER_REGEX);
    if (pathMatch) {
      if (url.includes('/member_qr/') && !url.includes('_')) {
        return url.replace('.png', `_${Date.now()}.png`);
      }
      const urlPhone = pathMatch[1];
      if (verifiedPhone && urlPhone !== verifiedPhone) {
        return `${cleanGatewayOrigin}/api/v2/member_qr/${verifiedPhone}_${Date.now()}.png`;
      }
      return url;
    }
    return null;
  }
  
  const configuredHosts = checkCRM.brand_config?.allowed_media_hosts || [
    'app360.my',
    'digitaloceanspaces.com',
    'cloudinary.com',
    'amazonaws.com'
  ];
  const isAllowed = configuredHosts.some(h => mediaOrigin.includes(String(h).toLowerCase().trim()));
  return isAllowed ? url : null;
}

// Absolute fallback guard if textStr is empty
if (!textStr) {
  textStr = `Welcome to ${brandName}! How can I help you today?`;
}

// Split bubbles if [MSG_SPLIT] is present
const rawParts = textStr.includes('[MSG_SPLIT]') ? textStr.split('[MSG_SPLIT]').map(s => s.trim()).filter(Boolean) : [textStr];
const items = [];

// If interactive button cards were generated (e.g. for vouchers or outlet list)
if (Array.isArray($json.interactiveItems) && $json.interactiveItems.length > 0) {
  for (const itPayload of $json.interactiveItems) {
    items.push({
      has_media: false,
      media_url: null,
      is_interactive_menu: true,
      interactive_payload: itPayload,
      caption: itPayload.interactive?.body?.text || '',
      text: itPayload.interactive?.body?.text || '',
      output: itPayload.interactive?.body?.text || ''
    });
  }
  return items;
}

for (const part of rawParts) {
  let itemText = part;
  let itemMedia = null;
  
  const tagStart = itemText.indexOf('[MEDIA_IMAGE:');
  if (tagStart !== -1) {
    const tagEnd = itemText.indexOf(']', tagStart);
    if (tagEnd !== -1) {
      itemMedia = itemText.substring(tagStart + '[MEDIA_IMAGE:'.length, tagEnd).trim();
      itemText = (itemText.substring(0, tagStart) + itemText.substring(tagEnd + 1)).trim();
    }
  } else if ($json.media_url && rawParts.length === 1) {
    itemMedia = $json.media_url;
  }
  
  const validMedia = sanitizeMediaUrl(itemMedia);
  if (!itemText) {
    itemText = validMedia ? (checkCRM.brand_name || 'Loyalty') : `Hello! How can I assist you today?`;
  }
  const safeCaption = itemText.length > maxCaptionLen ? itemText.slice(0, maxCaptionLen) + '...' : itemText;
  
  items.push({
    has_media: !!validMedia,
    media_url: validMedia,
    is_interactive_menu: Boolean($json.isInteractiveMenu && $json.interactiveMenuPayload),
    interactive_payload: $json.interactiveMenuPayload || null,
    caption: safeCaption,
    text: safeCaption,
    output: safeCaption
  });
}

return items.length > 0 ? items : [{ has_media: false, media_url: null, caption: 'Hello! How can I assist you today?', text: 'Hello! How can I assist you today?', output: 'Hello!' }];