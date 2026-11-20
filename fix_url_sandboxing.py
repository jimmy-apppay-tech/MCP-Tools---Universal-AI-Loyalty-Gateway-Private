import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
code = pm['parameters']['jsCode']

# Look at line 110 to 170 of code
# We replace the URL constructor with pure regex URL parsing:
old_sec_start = "// ----------------------------------------------------------------------------\n// 3. Regex-Strict Security Allowlist for Media URLs"

# Let's write the clean, safe URL validator that does NOT depend on URL global:
clean_pm_code = """// ============================================================================
// Robust Media, Structured JSON, Bubble Splitter & Secure WhatsApp Formatter v22
// Absolute Node Safety, Verified Phone Fallback & Robust QR Media Delivery
// ============================================================================

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const checkCRM = $('Check Member In CRM')?.item?.json || $('Check Member In CRM')?.first?.()?.json || {};
const brandName = checkCRM.brand_name || 'our store';

// Robust verified phone resolution (never empty)
const verifiedPhone = String($json.phone || $json.contact || ext.senderPhone || checkCRM.contact || '').replace(/\\D/g, '');

// ----------------------------------------------------------------------------
// 1. Direct handling of Direct Register CRM Member response
// ----------------------------------------------------------------------------
const isFromDirectRegister = ($json.action === 'register') || 
                             ($json.nodeSource === 'direct_registration') ||
                             ($json.crm_response !== undefined && $json.status === 'registered');
if (isFromDirectRegister) {
  const isSuccess = ($json.status === 'success') || 
                    ($json.status === 'registered') ||
                    ($json.crm_response && $json.crm_response.code === '000') ||
                    ($json.crm_response && $json.crm_response.status === 'success') ||
                    ($json.data && $json.data.customer_id);

  if (isSuccess) {
    const memberName = $json.member_name || $json.data?.first_name || $json.data?.name || $json.result?.first_name || 'Member';
    const successMsg = `🎉 Welcome to ${brandName}, ${memberName}!\\n\\nYour membership account has been successfully created. You can now earn points and enjoy exclusive member perks! ✨\\n\\nHow can I help you today?`;
    return {
      has_media: false,
      media_url: null,
      caption: successMsg,
      text: successMsg,
      output: successMsg
    };
  } else {
    let rawMsg = '';
    if (typeof $json.message === 'string') rawMsg = $json.message;
    if ($json.crm_response && typeof $json.crm_response.message === 'string') rawMsg += ' ' + $json.crm_response.message;
    if ($json.error && typeof $json.error.message === 'string') rawMsg += ' ' + $json.error.message;

    let userNotice = 'Our registration service could not process the request at this moment.';
    if (rawMsg.includes('Phone number used by other user') || rawMsg.includes('already registered') || rawMsg.includes('already exists')) {
      userNotice = 'This phone number is already registered in our system!';
    } else if (rawMsg.includes('Must enter name') || rawMsg.includes('name is required')) {
      userNotice = 'Please provide a valid name to complete registration.';
    } else if (rawMsg.includes('Password') || rawMsg.includes('password')) {
      userNotice = 'The password provided does not meet requirements.';
    }

    const failMsg = `We apologize, but we couldn't complete your registration right now. ⚠️\\n\\nNotice: ${userNotice}\\n\\nPlease reply *Sign up* to try again, or chat with us for assistance. 😊`;
    return {
      has_media: false,
      media_url: null,
      caption: failMsg,
      text: failMsg,
      output: failMsg
    };
  }
}

// ----------------------------------------------------------------------------
// 2. Normal Agent or FastPath output parsing
// ----------------------------------------------------------------------------
let rawOutput = $json.output || $json.text || $json.fastOutput || '';
const hasError = !!$json.error || ($json.status && $json.status === 'error');
if (hasError) console.error('[loyalty-bot] agent error:', JSON.stringify($json.error ?? $json).slice(0, 500));

let cleanedText = '';
let mediaUrl = $json.media_url || null;

// Support A: Structured JSON responses
if (typeof rawOutput === 'object' && rawOutput !== null) {
  if (rawOutput.media && rawOutput.media.url) {
    mediaUrl = rawOutput.media.url;
  }
  cleanedText = rawOutput.message || rawOutput.caption || rawOutput.text || '';
} else {
  // Support B: Plain text string or stringified JSON
  let textStr = String(rawOutput || '').trim();
  
  if (textStr.startsWith('{') && textStr.endsWith('}')) {
    try {
      const parsedObj = JSON.parse(textStr);
      if (parsedObj.media && parsedObj.media.url) {
        mediaUrl = parsedObj.media.url;
      }
      textStr = parsedObj.message || parsedObj.caption || parsedObj.text || textStr;
    } catch (e) {}
  }

  // Support C: Tag interception
  const tagStart = textStr.indexOf('[MEDIA_IMAGE:');
  if (tagStart !== -1) {
    const tagEnd = textStr.indexOf(']', tagStart);
    if (tagEnd !== -1) {
      if (!mediaUrl) {
        mediaUrl = textStr.substring(tagStart + '[MEDIA_IMAGE:'.length, tagEnd).trim();
      }
      textStr = (textStr.substring(0, tagStart) + textStr.substring(tagEnd + 1)).trim();
    }
  }
  cleanedText = textStr;
}

// ----------------------------------------------------------------------------
// 3. Robust Regex Security Allowlist (Zero URL dependency for sandbox safety)
// ----------------------------------------------------------------------------
if (mediaUrl) {
  mediaUrl = String(mediaUrl).trim();
  
  // Guard 1: Reject path traversal attacks
  const hasTraversal = mediaUrl.includes('..') || /%2e|%2f|%5c|\\\\/i.test(mediaUrl);
  if (hasTraversal) {
    mediaUrl = null;
  } else {
    // Parse protocol, host, and path via robust regex (compatible with all JS sandboxes)
    const urlMatch = mediaUrl.match(/^(https?:\\/\\/[^\\/?#]+)([^?#]*)/i);
    if (!urlMatch) {
      mediaUrl = null;
    } else {
      const mediaOrigin = urlMatch[1].toLowerCase();
      const mediaPath = urlMatch[2];
      
      const cleanGatewayOrigin = String(gatewayBaseUrl).trim().replace(/\\/+$/, '').toLowerCase();
      
      if (mediaOrigin === cleanGatewayOrigin || mediaOrigin.includes('onrender.com')) {
        // STRICT REGEX: Only exact allowed member endpoints on the gateway
        const ALLOWED_MEMBER_REGEX = /^\\/api\\/(?:v2\\/)?(?:member_qr|stamp_card|voucher_photo|voucher_card)\\/(\\d{8,15})(?:_\\d+)?\\.(?:png|jpg)$/i;
        const pathMatch = mediaPath.match(ALLOWED_MEMBER_REGEX);
        
        if (pathMatch) {
          const urlPhone = pathMatch[1];
          if (verifiedPhone && urlPhone !== verifiedPhone) {
            mediaUrl = `${cleanGatewayOrigin}/api/v2/member_qr/${verifiedPhone}.png`;
          }
        } else {
          // Reject non-whitelisted paths
          mediaUrl = null;
        }
      } else {
        // Check allowed media hosts
        const configuredHosts = checkCRM.brand_config?.allowed_media_hosts || [
          'app360.my',
          'digitaloceanspaces.com',
          'cloudinary.com'
        ];
        const isAllowedDomain = configuredHosts.some(h => {
          const cleanH = String(h).toLowerCase().trim().replace(/^https?:\\/\\//, '').replace(/\\/.*$/, '');
          return mediaOrigin.includes(cleanH);
        });
        if (!isAllowedDomain) {
          mediaUrl = null;
        }
      }
    }
  }
}

// Neutral Dynamic Fallback
if (!cleanedText || hasError || cleanedText === 'undefined' || cleanedText === 'null') {
  const isMember = (checkCRM.status === 'already_registered');
  const memberName = checkCRM.member_name || '';
  const greeting = memberName ? `Hey ${memberName}! ` : 'Hello! ';

  if (isMember) {
    cleanedText = `${greeting}✨ Welcome back to ${brandName}.[MSG_SPLIT]How can I assist you today? 😊`;
  } else {
    cleanedText = `Hello! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today? Feel free to ask about our store locations or today's deals! 😊`;
  }
}

// Enforce WhatsApp 1024 character limit guard for captions
const maxCaptionLen = 1000;

// Support multi-bubble chat via [MSG_SPLIT]
if (cleanedText.includes('[MSG_SPLIT]')) {
  const parts = cleanedText.split('[MSG_SPLIT]').map(s => s.trim()).filter(Boolean);
  
  if (mediaUrl) {
    const firstCaption = parts[0].length > maxCaptionLen ? parts[0].slice(0, maxCaptionLen) + '...' : parts[0];
    const items = [
      {
        has_media: true,
        media_url: mediaUrl,
        caption: firstCaption,
        text: parts[0],
        output: parts[0]
      }
    ];
    for (let i = 1; i < parts.length; i++) {
      const p = parts[i];
      const safe = p.length > maxCaptionLen ? p.slice(0, maxCaptionLen) + '...' : p;
      items.push({
        has_media: false,
        media_url: null,
        caption: safe,
        text: p,
        output: p
      });
    }
    return items;
  } else {
    return parts.map(part => {
      const safe = part.length > maxCaptionLen ? part.slice(0, maxCaptionLen) + '...' : part;
      return {
        has_media: false,
        media_url: null,
        caption: safe,
        text: part,
        output: part
      };
    });
  }
}

const safeCaption = cleanedText.length > maxCaptionLen ? cleanedText.slice(0, maxCaptionLen) + '...' : cleanedText;

return {
  has_media: !!mediaUrl,
  media_url: mediaUrl,
  caption: safeCaption,
  text: cleanedText,
  output: cleanedText,
};
"""

pm['parameters']['jsCode'] = clean_pm_code

clean_payload = {
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print("PUT status:", res.status_code)
act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print("Activate status:", act.status_code)
