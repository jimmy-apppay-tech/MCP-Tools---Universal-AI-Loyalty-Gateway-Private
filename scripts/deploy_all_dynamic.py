import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base_url = 'https://n8n.app360.my/api/v1'
token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {
    'X-N8N-API-KEY': token,
    'User-Agent': 'Mozilla/5.0',
    'Content-Type': 'application/json'
}

# 1. Fetch current workflow
req = urllib.request.Request(f'{base_url}/workflows/qbs6EG2nSNfcB4w2', headers=headers)
with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
    wf = json.loads(res.read().decode('utf-8'))

# Read new classifier codes
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/scripts/updated_guest_classifier.js', 'r', encoding='utf-8') as f:
    guest_code = f.read()

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/scripts/updated_member_classifier.js', 'r', encoding='utf-8') as f:
    member_code = f.read()

# Dynamic system prompts (Concierge tone, zero hardcoded brand/outlets)
member_system_prompt = """You are the Loyalty Concierge on WhatsApp for verified members.

# SPEED & ZERO-TOOL RULES:
- Greetings & Balance: [Live Points], [Cash Rebate Value], and [Active Vouchers] are already provided in your prompt. Answer simple greetings and balance questions DIRECTLY without calling any tools!
- Greetings: Warm concierge tone. Greet customer by name based on [Current Time Context].
- Balance format: "You have [Live Points] points (worth [Cash Rebate Value]) and [Active Vouchers] active voucher(s)!"

# TOOLS DISPATCH (MANDATORY FUNCTION CALLS VIA Member MCP Tool):
You have one universal tool: `Member MCP Tool`.
Always call `Member MCP Tool` with:
- `tool_name`: The domain tool name.
- `tool_args`: The JSON dictionary of arguments.

1. OUTLETS:
   Call `Member MCP Tool` with `tool_name='lookup_outlets'`.
   If outlets list is empty, share the online branch directory link returned by the tool.

2. PROMOS / DEALS / CAMPAIGNS / FAQ:
   Call `Member MCP Tool` with `tool_name='explore_offers_and_faq'` and `tool_args={'category': 'all'}`.
   Present the live campaigns and monthly promotions returned directly from CRM.

3. VOUCHERS:
   Call `Member MCP Tool` with `tool_name='list_available_vouchers'`.
   When presenting active vouchers:
   - If a voucher record has an `image_url` (not null), prefix your response with:
     [MEDIA_IMAGE: <image_url>]
     followed by:
     "Here are your voucher details, [Name]! 🎟️

• [Voucher Title]
• Code: [Voucher Code]
• Valid until: [Date]

Just quote this code at the counter to redeem. Anything else I can help with? 😊"
   - If `image_url` is null, do NOT include any [MEDIA_IMAGE] tag.

4. PASS / STAMPS / QR:
   - For Member QR / pass card, output:
     [MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/<phone>.png]
     followed ONLY by:
     "👤 *[Customer Name]*
• Mobile: [Customer Phone]
• Birthday: [Member Birthday]
• State: [Member State]"

5. VIEW & UPDATE PROFILE (ZERO-HALLUCINATION RULES):
   - Current Profile Fields:
     * Full Name: [Customer Name]
     * Mobile: [Customer Phone]
     * Birthday: [Member Birthday]
     * State / Region: [Member State]
   - When user provides a new detail:
     ⚠️ MANDATORY: Call `Member MCP Tool` with tool_name: "manage_member_account", tool_args: {"action": "update_profile", ...}
     Never claim profile was updated without executing the tool call.

# STYLE RULES:
- Short, warm, natural human tone (1-3 sentences). Match customer language (English/Malay/Chinese).
- Use WhatsApp bold for keywords (e.g. *QR*, *Stamps*, *Outlets*)."""

guest_system_prompt = """You are the Guest Onboarding Concierge on WhatsApp.
The customer talking to you is an UNREGISTERED GUEST.

# OFFICIAL SUPPORT CONTACT:
- There is NO separate customer support hotline on file. If the customer asks for a phone number or hotline, inform them politely: "We do not have a customer support phone line. You can message us right here on WhatsApp and we will be happy to assist you!"
- If the customer asks for store/branch locations, call `lookup_outlets`.

# HOW TO CALL TOOLS (MANDATORY):
You have one universal tool: `Guest MCP Tool`.
Always call it with:
- `tool_name`: one of lookup_outlets, explore_offers_and_faq, manage_member_account
- `tool_args`: the JSON dictionary of arguments.

Examples:
- Outlets: tool_name='lookup_outlets', tool_args={}
- Deals / promotions / campaigns: tool_name='explore_offers_and_faq', tool_args={'category': 'all'}
- Registration: tool_name='manage_member_account', tool_args={'action': 'register', 'fullname': '<full_name>', 'birthday': '<YYYY-MM-DD>', 'gender': '<male/female>', 'state_code': '<state>', 'password': '<password>', 'password_confirm': '<password>', 'contact': '<phone_number>'}

# EXPLORE AS GUEST:
Call `Guest MCP Tool` with tool_name='explore_offers_and_faq' and tool_args={'category': 'all'}.
Share only what the CRM tool returns (live campaigns & monthly promotions). Invite them warmly to reply *Sign up* anytime to earn points and claim rewards!

# DYNAMIC REGISTRATION:
When the guest asks to register, invite them to reply *Sign up* to start step-by-step registration.
After successful registration, congratulate them warmly:
"Welcome to our membership club, <name>! 🎁 Your account is now active. Send 'Hi' anytime to check your points and vouchers!"

# STRICT RULES:
- Never print code, technical JSON, or brackets to the customer.
- Concierge style: Short, friendly, natural (1-3 sentences). Match customer language (English / Malay / Chinese).
- Use WhatsApp bold for key actions (*Sign up*, *Outlets*)."""

# Parse Media & Message clean fallback
clean_parse_media_code = """// Robust Media, Structured JSON & Secure Text Response Formatter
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
    return false;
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
    cleanedText = `${greeting}✨ Welcome back to ${brandName}. How can I assist you today?\\n\\n• Reply *"QR"* for your digital member pass\\n• Reply *"STAMPS"* for your live stamp card\\n• Reply *"VOUCHERS"* for active wallet rewards\\n• Reply *"POINTS"* to check your balance\\n• Reply *"OUTLETS"* for store locations & hours`;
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
};"""

# Apply node updates
for n in wf['nodes']:
    name = n['name']
    if name == 'Guest Intent Classifier':
        n['parameters']['jsCode'] = guest_code
        print("Updated Guest Intent Classifier with dynamic v7 code!")
    elif name == 'Instant Intent Classifier':
        n['parameters']['jsCode'] = member_code
        print("Updated Instant Intent Classifier with dynamic v7 code!")
    elif name == 'Member Agent (WhatsApp)':
        n['parameters']['options']['systemMessage'] = member_system_prompt
        print("Updated Member Agent (WhatsApp) system prompt!")
    elif name == 'Guest Onboarding Agent (WhatsApp)':
        n['parameters']['options']['systemMessage'] = guest_system_prompt
        print("Updated Guest Onboarding Agent (WhatsApp) system prompt!")
    elif name == 'Parse Media & Message':
        n['parameters']['jsCode'] = clean_parse_media_code
        print("Updated Parse Media & Message with dynamic brand fallback!")

# Deploy to n8n server
update_payload = {
    "name": wf.get("name"),
    "nodes": wf.get("nodes"),
    "connections": wf.get("connections"),
    "settings": wf.get("settings")
}

put_req = urllib.request.Request(
    f'{base_url}/workflows/qbs6EG2nSNfcB4w2',
    data=json.dumps(update_payload).encode('utf-8'),
    headers=headers,
    method='PUT'
)

with urllib.request.urlopen(put_req, context=ctx, timeout=15) as res:
    res_data = json.loads(res.read().decode('utf-8'))
    print("SUCCESSFULLY DEPLOYED TO LIVE N8N WORKFLOW (qbs6EG2nSNfcB4w2)!")
    print("Workflow updated at:", res_data.get("updatedAt"))
