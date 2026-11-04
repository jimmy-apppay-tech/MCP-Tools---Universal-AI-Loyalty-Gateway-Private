import json

files = [
    r"C:\Users\user\Downloads\Universal Loyalty AI Agent - Dual Mode (Guest vs Member).json",
    r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\n8n_Universal_Loyalty_Agent.json"
]

correct_js = """// Dynamic Customer Identity Extractor (Zero hardcoded values)
const entry = $json.entry?.[0]?.changes?.[0]?.value;
const message = entry?.messages?.[0] || $json.messages?.[0];
const contact = entry?.contacts?.[0] || {};

if (!message || !message.from) {
  return [];
}

let senderPhone = String(message.from).replace(/\\D/g, '');
let senderName = contact.profile?.name || 'Guest';

let userText = message.text?.body;
if (!userText) {
  if (message.type === 'interactive') {
    userText = message.interactive?.button_reply?.title || message.interactive?.list_reply?.title || '[Button Clicked]';
  } else if (message.type === 'image') {
    userText = '[Image attached]';
  } else {
    userText = 'Hello';
  }
}

// ========================================================
// GLOBAL CONFIG: Change this URL here only (1 single place!)
// ========================================================
const gatewayBaseUrl = 'https://resistance-bureau-newark-lift.trycloudflare.com';

return {
  senderPhone,
  senderName,
  userText: userText.trim(),
  messageId: message.id,
  gatewayUrl: `${gatewayBaseUrl}/api/mcp_runner`
};"""

for p in files:
    with open(p, "r", encoding="utf-8") as f:
        wf = json.load(f)
    for n in wf["nodes"]:
        if n["name"] == "Extract Dynamic User":
            n["parameters"]["jsCode"] = correct_js
    with open(p, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2, ensure_ascii=False)
    print("Fixed jsCode in:", p)
