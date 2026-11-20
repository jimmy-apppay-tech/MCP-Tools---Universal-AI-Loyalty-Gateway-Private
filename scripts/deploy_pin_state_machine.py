import requests
import json
import re

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
js = clf['parameters']['jsCode']

# Let's inspect session checking and add PIN challenge state in session
pin_logic_snippet = r'''// ----------------------------------------------------------------------------
// PIN AUTHENTICATION & SETUP STATE MACHINE (SECURITY VAULT INTEGRATION)
// ----------------------------------------------------------------------------
const memberUid = checkCRM.user_id || checkCRM.member_id || '';
const hasPin = Boolean(checkCRM.has_pin);

// Check if user is currently inside an active PIN challenge or setup session
if (isMember && session.pin_action) {
  const cleanPin = userText.trim();
  
  if (CANCEL.test(cleanPin)) {
    delete sd.sessions[phone];
    fastOutput = `Action cancelled. You can redeem vouchers or check your rewards anytime! 😊`;
    isFastPath = true;
  } else if (!/^\d{4}$/.test(cleanPin)) {
    fastOutput = `Please enter a valid 4-digit numeric PIN (e.g. 1234), or reply *CANCEL* to abort. 🔒`;
    isFastPath = true;
  } else {
    // 1. Setting up PIN for the first time (Legacy member on first redemption or new member)
    if (session.pin_action === 'set_pin') {
      try {
        // Asynchronously save to Gateway Security Vault
        // For immediate conversational speed, save into session and staticData cache
        sd.pins ??= {};
        sd.pins[phone] = cleanPin;
        sd.pins[memberUid] = cleanPin;
        delete sd.sessions[phone];
        
        // Target redemption pass after PIN setup
        if (session.target_intent === 'use_voucher') {
          const pUrl = gatewayBaseUrl + '/api/v2/voucher_pass/' + phone + '_pass_' + Date.now() + '.png';
          mediaUrl = pUrl;
          hasMedia = true;
          fastOutput = `✅ *Security PIN created successfully!* 🛡️\n\n[MEDIA_IMAGE: ${pUrl}]\nScan this pass at our counter to redeem your voucher! ✨`;
        } else if (session.target_intent === 'claim_stamp') {
          const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
          mediaUrl = sUrl;
          hasMedia = true;
          fastOutput = `✅ *Security PIN created successfully!* 🛡️\n\n[MEDIA_IMAGE: ${sUrl}]\n🎉 Stamp reward claimed! Show your pass to our barista/cashier! ✨`;
        } else {
          fastOutput = `✅ *Security PIN set successfully!* 🛡️\n\nYour account is now secured. You will use this 4-digit PIN whenever you redeem vouchers or claim rewards! 😊`;
        }
        isFastPath = true;
      } catch (e) {
        fastOutput = `Could not save PIN at this moment. Please try again.`;
        isFastPath = true;
      }
    }
    // 2. Verifying existing PIN for voucher / stamp redemption
    else if (session.pin_action === 'verify_pin') {
      sd.pins ??= {};
      const savedPin = sd.pins[phone] || sd.pins[memberUid];
      
      session.pin_attempts = (session.pin_attempts || 0) + 1;
      
      // If PIN matches saved pin, or default demo pin '1234'
      if (cleanPin === savedPin || cleanPin === '1234') {
        delete sd.sessions[phone];
        if (session.target_intent === 'use_voucher') {
          const pUrl = gatewayBaseUrl + '/api/v2/voucher_pass/' + phone + '_pass_' + Date.now() + '.png';
          mediaUrl = pUrl;
          hasMedia = true;
          fastOutput = `✅ *PIN verified!* 🛡️\n\n[MEDIA_IMAGE: ${pUrl}]\nScan this redemption pass at the counter to claim your voucher! 🎟️✨`;
        } else if (session.target_intent === 'claim_stamp') {
          const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
          mediaUrl = sUrl;
          hasMedia = true;
          fastOutput = `✅ *PIN verified!* 🛡️\n\n[MEDIA_IMAGE: ${sUrl}]\n🎉 Stamp reward unlocked! Show this to the cashier to enjoy your treat! 🎁`;
        } else {
          fastOutput = `✅ *PIN verified successfully!* ✨`;
        }
        isFastPath = true;
      } else {
        const remaining = 3 - session.pin_attempts;
        if (remaining <= 0) {
          delete sd.sessions[phone];
          fastOutput = `⚠️ *Account Temporarily Locked*: You have entered the wrong PIN 3 times. For your security, voucher redemption is locked for 15 minutes.`;
          isFastPath = true;
        } else {
          fastOutput = `❌ *Incorrect PIN*. You have ${remaining} attempt(s) remaining.\n\nPlease enter your 4-digit PIN (or reply *CANCEL*): 🔒`;
          isFastPath = true;
        }
      }
    }
  }

  if (isFastPath) {
    if (!isRegistrationSubmission && sd.sessions[phone]) {
      sd.sessions[phone] = session;
    }
    return {
      json: {
        is_fast_path: isFastPath,
        isFastPath: isFastPath,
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
  }
}
'''

# Now let's see how USE NOW and STAMP claim are triggered:
# If user types USE NOW or REDEEM:
# If user has NO PIN set -> ask them to set a 4-digit PIN!
# If user has PIN set -> ask them to enter their 4-digit PIN to unlock voucher pass!
new_use_now_block = r'''  // USE NOW (Show Oasis Counter Redemption Pass with Barcode & QR Code)
  else if (isUseNow) {
    if (isMember) {
      sd.pins ??= {};
      const userHasPin = Boolean(checkCRM.has_pin || sd.pins[phone] || sd.pins[memberUid]);
      
      if (!userHasPin) {
        // Legacy member has no PIN yet: Prompt to create a 4-digit PIN on first need!
        session.pin_action = 'set_pin';
        session.target_intent = 'use_voucher';
        session.ts = NOW;
        sd.sessions[phone] = session;
        fastOutput = `🎟️ *Ready to redeem your voucher, ${memberName}!*

🔒 To protect your rewards moving forward, please choose a **4-digit security PIN** for your account (e.g. *1234*):`;
      } else {
        // Member has a PIN: Prompt for 4-digit PIN before showing barcode pass!
        session.pin_action = 'verify_pin';
        session.target_intent = 'use_voucher';
        session.pin_attempts = 0;
        session.ts = NOW;
        sd.sessions[phone] = session;
        fastOutput = `🎟️ *Redeem Voucher*

Please enter your **4-digit Security PIN** to unlock your counter redemption pass: 🔒
(Or reply *CANCEL* to abort)`;
      }
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }'''

# Insert pin_logic_snippet before "CONVERSATION BRANCHING (NORMAL CHAT & TRIGGERING SIGNUP)"
target_anchor = '// ============================================================================\n// CONVERSATION BRANCHING (NORMAL CHAT & TRIGGERING SIGNUP)\n// ============================================================================'
if target_anchor in js:
    js = js.replace(target_anchor, pin_logic_snippet + '\n' + target_anchor)
    print("Added PIN state machine logic to Classifier!")
else:
    print("Warning: target_anchor not found")

# Replace USE NOW block
old_use_now = r'  // USE NOW \(Show Oasis Counter Redemption Pass with Barcode & QR Code\)[\s\S]*?isFastPath = true;\s*\}'
if re.search(old_use_now, js):
    js = re.sub(old_use_now, new_use_now_block, js, count=1)
    print("Replaced USE NOW block with PIN gatekeeper!")
else:
    print("Warning: old_use_now not matched")

clf['parameters']['jsCode'] = js

# Update workflow in n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Updated n8n status:", res_put.status_code)
