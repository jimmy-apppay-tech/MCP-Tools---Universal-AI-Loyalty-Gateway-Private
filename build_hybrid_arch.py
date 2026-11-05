import json

file_paths = [
    r"c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\n8n_Universal_Loyalty_Agent.json",
    r"C:\Users\user\Downloads\Universal Loyalty AI Agent - Dual Mode (Guest vs Member).json"
]

# We will add an "Instant Intent Router" code node between "Route: Member or Guest?" and "Member Agent (WhatsApp)"
# If intent matches fast-path:
# 1. Direct Balance/Points query -> outputs instant text directly! (0.01s)
# 2. Direct QR Pass / Member Card query -> outputs [MEDIA_IMAGE: .../api/member_qr/...]! (0.01s)
# 3. Direct Stamp Card query -> outputs [MEDIA_IMAGE: .../api/stamp_card/...]! (0.01s)
# 4. Direct Outlets/Branches query -> calls /api/mcp_runner lookup_outlets directly! (0.3s)
# 5. Direct Profile Edit (e.g. 'change name to ...' or 'state to ...') -> calls /api/mcp_runner update_profile directly! (0.5s)
# 6. Fallback / Conversational -> proceeds to Member Agent (Ollama)

fast_intent_code = """// Enterprise Instant Intent Classifier & Fast-Path Router
const userText = ($('Extract Dynamic User').item.json.userText || '').trim();
const lower = userText.toLowerCase();
const phone = $('Extract Dynamic User').item.json.senderPhone;
const gatewayBaseUrl = $('Extract Dynamic User').item.json.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const memberData = $('Check Member In CRM').item.json || {};

const memberName = memberData.member_name || 'Member';
const points = memberData.point_balance ?? 0;
const cashRebate = memberData.cash_rebate_value || 'RM 0.00';
const vouchersCount = memberData.vouchers_count ?? 0;
const birthday = memberData.birthday || 'None';
const state = memberData.state || 'None';

let fastOutput = null;
let isFastPath = false;

// 1. FAST PATH: Member QR / Digital Pass
if (/^(qr|pass|card|member card|my card|barcode|show qr|scan)$/i.test(lower) || lower === '1') {
  fastOutput = `[MEDIA_IMAGE: ${gatewayBaseUrl}/api/member_qr/${phone}.png]\nHere is your official Oasis Member Pass, ${memberName}! ✨ Scan this at the cashier counter to earn points and redeem your rewards.`;
  isFastPath = true;
}

// 2. FAST PATH: Stamp Card / Stamps
else if (/^(stamp|stamps|stamp card|stampo cardo|my stamps|cop)$/i.test(lower)) {
  fastOutput = `[MEDIA_IMAGE: ${gatewayBaseUrl}/api/stamp_card/${phone}.png]\nHere's your live Stamp Card, ${memberName}! 🎉 Collect stamps with every purchase to unlock exclusive brand gifts!`;
  isFastPath = true;
}

// 3. FAST PATH: Balance / Points Inquiry
else if (/^(balance|points|point|my points|check points|check balance|rebate|baki)$/i.test(lower)) {
  fastOutput = `Hey ${memberName}! ✨\n\n• *Live Points:* ${points} pts (worth *${cashRebate}* instant rebate)\n• *Active Vouchers:* ${vouchersCount}\n\nWould you like me to pull up your QR code pass to scan at the counter?`;
  isFastPath = true;
}

// 4. FAST PATH: Show Profile / Edit Profile overview
else if (/^(show profile|view profile|profile|my profile|edit profile)$/i.test(lower)) {
  fastOutput = `Here is your current profile info, ${memberName}:\n\n1. *Full Name:* ${memberName}\n2. *Mobile:* ${phone} *(Linked to WhatsApp)*\n3. *Birthday:* ${birthday}\n4. *State / Region:* ${state}\n\nWhich detail would you like to update? (e.g. reply *"Change name to [Your Name]"* or *"State to Selangor"*) ✨`;
  isFastPath = true;
}

return {
  is_fast_path: isFastPath,
  output: fastOutput,
  userText: userText,
  phone: phone
};
"""

print("Fast intent code ready!")
