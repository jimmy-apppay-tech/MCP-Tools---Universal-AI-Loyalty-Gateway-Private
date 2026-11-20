import asyncio, httpx, json

N8N_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
WF_ID = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': N8N_KEY}

new_parse_media_code = '''// Robust Media, Structured JSON & Secure Text Response Formatter
let rawOutput = $json.output || $json.text || $json.fastOutput || '';
const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const base = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const phone = String($json.phone || ext.senderPhone || '').replace(/\\D/g, '');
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
  const mediaMatch = textStr.match(/\\[MEDIA_IMAGE:\\s*([^\\]]+)\\]/i);
  if (mediaMatch) {
    mediaUrl = mediaMatch[1].trim();
    textStr = textStr.replace(/\\[MEDIA_IMAGE:\\s*([^\\]]+)\\]/i, '').trim();
  }
  cleanedText = textStr;
}

// Security: Verify URL origin and path strictly
const okUrl = u => {
  try {
    const x = new URL(u);
    const expectedOrigin = new URL(base).origin;
    // Allow CRM DigitalOcean spaces CDN for promo/campaign/voucher images
    if (x.hostname.includes('digitaloceanspaces.com')) {
      return true;
    }
    if (x.origin !== expectedOrigin && !x.hostname.includes('onrender.com')) {
      return false;
    }
    if (/\\.\\.|%2e|%2f|%5c|\\\\/i.test(String(u))) return false;
    
    if (/^\\/api(\\/v2)?\\/(member_qr|stamp_card)\\//.test(x.pathname)) {
      const file = x.pathname.split('/').pop() || '';
      return file === `${phone}.png` || (file.startsWith(`${phone}_`) && file.endsWith('.png'));
    }
    
    if (/^\\/api(\\/v2)?\\/voucher_photo\\//.test(x.pathname)) {
      const file = x.pathname.split('/').pop() || '';
      return file === `${phone}.jpg` || (file.startsWith(`${phone}_`) && file.endsWith('.jpg'));
    }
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
    cleanedText = `${greeting}✨ Welcome back to ${brandName}. How can I assist you today?\\n\\n• Reply *\"QR\"* for your digital member pass\\n• Reply *\"STAMPS\"* for your live stamp card\\n• Reply *\"VOUCHERS\"* for active wallet rewards\\n• Reply *\"POINTS\"* to check your balance\\n• Reply *\"OUTLETS\"* for store locations & hours`;
  } else {
    cleanedText = `Hello and welcome to ${brandName}! 👋\\n\\nYou're currently browsing as our guest. Feel free to ask about our store locations or today's deals!\\n\\nWhenever you'd like to start earning points and unlock welcome rewards, just reply *Sign up* anytime. ✨\\n\\nHow can I help you today?`;
  }
}

// Enforce WhatsApp 1024 character limit guard for image captions
const maxCaptionLen = 1000;
const safeCaption = cleanedText.length > maxCaptionLen ? cleanedText.slice(0, maxCaptionLen) + '...' : cleanedText;

// Clean out legacy [MSG_SPLIT] to maintain single clean message bubbles
const unifiedText = cleanedText.replace(/\\[MSG_SPLIT\\]/g, '\\n\\n');

return {
  has_media: !!mediaUrl,
  media_url: mediaUrl,
  caption: safeCaption.replace(/\\[MSG_SPLIT\\]/g, '\\n\\n'),
  text: unifiedText,
  output: unifiedText
};'''

async def deploy():
    async with httpx.AsyncClient() as client:
        r = await client.get(f'https://n8n.app360.my/api/v1/workflows/{WF_ID}', headers=headers)
        wf = r.json()
        for n in wf.get('nodes', []):
            if n['name'] == 'Parse Media & Message':
                n['parameters']['jsCode'] = new_parse_media_code
                print('Updated Parse Media & Message with CDN support!')
                
        payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        res = await client.put(f'https://n8n.app360.my/api/v1/workflows/{WF_ID}', headers=headers, json=payload)
        print('Workflow update status:', res.status_code)

asyncio.run(deploy())
