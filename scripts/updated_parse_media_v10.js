// Robust Media, Structured JSON, Bubble Splitter & Dynamic Concierge Formatter
let rawOutput = $json.output || $json.text || $json.fastOutput || '';
const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const base = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const phone = String($json.phone || ext.senderPhone || '').replace(/\D/g, '');
const hasError = !!$json.error || ($json.status && $json.status === 'error');
if (hasError) console.error('[loyalty-bot] agent error:', JSON.stringify($json.error ?? $json).slice(0, 500));

let cleanedText = '';
let mediaUrl = null;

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

  // Support C: Intercept [MEDIA_IMAGE: ...] tags
  const mediaMatch = textStr.match(/\[MEDIA_IMAGE:\s*([^\]]+)\]/i);
  if (mediaMatch) {
    mediaUrl = mediaMatch[1].trim();
    textStr = textStr.replace(/\[MEDIA_IMAGE:\s*([^\]]+)\]/i, '').trim();
  }
  cleanedText = textStr;
}

// Security: Verify URL origin strictly
const okUrl = u => {
  try {
    const x = new URL(u);
    const expectedOrigin = new URL(base).origin;
    if (x.hostname.includes('digitaloceanspaces.com')) return true;
    if (x.origin !== expectedOrigin && !x.hostname.includes('onrender.com')) return false;
    if (/\.\.|%2e|%2f|%5c|\\/i.test(String(u))) return false;
    return true;
  } catch (e) {
    return false;
  }
};

if (mediaUrl && !okUrl(mediaUrl)) {
  mediaUrl = null;
}

if (mediaUrl) {
  mediaUrl = mediaUrl.split('?')[0];
}

// Neutral Dynamic Fallback (Zero hardcoded brand or store)
if (!cleanedText || hasError || cleanedText === 'undefined' || cleanedText === 'null') {
  const checkCRM = $('Check Member In CRM')?.item?.json || {};
  const isMember = (checkCRM.status === 'already_registered');
  const brandName = checkCRM.brand_name || 'our store';
  const memberName = checkCRM.member_name || '';
  const greeting = memberName ? `Hey ${memberName}! ` : 'Hello! ';

  if (isMember) {
    cleanedText = `${greeting}✨ Welcome back to ${brandName}.[MSG_SPLIT]How can I assist you today? Feel free to ask about your points, active vouchers, or our store locations! 😊`;
  } else {
    cleanedText = `Hello! Welcome to ${brandName} 👋[MSG_SPLIT]Feel free to ask about our store locations or today's deals! Reply *Sign up* anytime to earn points & rewards. ✨`;
  }
}

// Enforce WhatsApp 1024 character limit guard for captions
const maxCaptionLen = 1000;

// Support multi-bubble chat via [MSG_SPLIT]
if (cleanedText.includes('[MSG_SPLIT]')) {
  const parts = cleanedText.split('[MSG_SPLIT]').map(s => s.trim()).filter(Boolean);
  
  if (mediaUrl) {
    // First bubble has media + caption, subsequent bubbles are text-only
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
    // Text-only bubbles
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
  output: cleanedText
};
