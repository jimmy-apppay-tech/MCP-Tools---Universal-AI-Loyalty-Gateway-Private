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
const phoneCheckInput = $('Check Custom Phone Available?')?.item?.json || {};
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

    const successMsg = `Your profile has been updated successfully! ✨\n\nUpdated Profile:\n• *Name:* ${updatedName}\n• *Phone:* +${updatedPhone}\n• *Birthday:* ${updatedBday}\n• *State:* ${updatedState}\n• *Member ID:* #${updatedId}`;
    return { has_media: false, media_url: null, caption: successMsg, text: successMsg, output: successMsg };
  } else {
    const failMsg = `Notice: ${$json.message || 'Profile could not be updated at this time. Please try again.'}`;
    return { has_media: false, media_url: null, caption: failMsg, text: failMsg, output: failMsg };
  }
}

// ----------------------------------------------------------------------------
// 1b. Direct handling of Direct Register CRM Member response
// ----------------------------------------------------------------------------
const isFromDirectRegister = ($json.action === 'register') || 
                             ($json.nodeSource === 'direct_registration') ||
                             ($json.user_id !== undefined && $json.status === 'success') ||
                             ($json.crm_response !== undefined);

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
    
    // Build clean direct media URL for WhatsApp image delivery (Member QR Badge)
    const cleanGatewayOrigin = gatewayBaseUrl.replace(/\/+$/, '');
    const qrMediaUrl = `${cleanGatewayOrigin}/api/v2/member_qr/${registeredContact}_${Date.now()}.png`;

    const successMsg = `🎉 *Welcome to ${brandName}, ${memberName}!*

Your membership account is now active! ✨` +
      (memberId ? `\n🆔 *Member ID*: #${memberId}` : '') +
      `\n📱 *Registered Phone*: +${registeredContact}` +
      `\n💰 *Welcome Bonus*: 100 Points credited` +
      `\n🎟️ *Vouchers*: 1x Welcome Voucher added to your wallet\n\n` +
      `Here is your **Digital Member QR Badge**! Show this at our counter to collect points and enjoy member privileges. 💳\n\n` +
      `Type *Points* or *Menu* anytime to view your rewards! 😊`;

    return {
      has_media: true,
      media_url: qrMediaUrl,
      caption: successMsg,
      text: successMsg,
      output: successMsg
    };
  } else {
    let rawMsg = '';
    if (typeof $json.message === 'string') rawMsg = $json.message;
    if ($json.crm_response && typeof $json.crm_response.message === 'string') rawMsg += ' ' + $json.crm_response.message;
    const failMsg = `We could not complete your registration at this time.\n\nNotice: ${rawMsg || 'Please try again.'}\n\nPlease reply *Sign up* to try again.`;
    return { has_media: false, media_url: null, caption: failMsg, text: failMsg, output: failMsg };
  }
}
}

// ----------------------------------------------------------------------------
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

const maxCaptionLen = 1000;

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
    caption: safeCaption,
    text: safeCaption,
    output: safeCaption
  });
}

return items.length > 0 ? items : [{ has_media: false, media_url: null, caption: 'Hello! How can I assist you today?', text: 'Hello! How can I assist you today?', output: 'Hello!' }];
