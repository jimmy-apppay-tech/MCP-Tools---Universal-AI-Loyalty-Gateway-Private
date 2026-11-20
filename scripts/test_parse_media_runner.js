const fs = require('fs');

const code = fs.readFileSync('scripts/updated_parse_media_v10.js', 'utf-8');

function runParse(output, mediaUrl = null) {
  const $json = { output };
  const $ = (nodeName) => ({
    item: { json: { senderPhone: '601130516004', gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com' } }
  });
  
  const fn = new Function('$json', '$', code);
  return fn($json, $);
}

const input1 = "Good morning, Jimmy Carrick! ✨ Welcome back to Oasis.[MSG_SPLIT]You have *20 points* (RM 0.20) and *1 active voucher(s)* ready. What can I help you with today? 😊";
const res1 = runParse(input1);
console.log('Result for text split: Array length =', Array.isArray(res1) ? res1.length : 'Not array');
if (Array.isArray(res1)) {
  res1.forEach((item, idx) => console.log(`Bubble ${idx + 1}: ${item.text}`));
}

const input2 = "[MEDIA_IMAGE: https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/test.jpg]\nHere is our promo! 🎁[MSG_SPLIT]Ask me if you want details! 😊";
const res2 = runParse(input2);
console.log('\nResult for media + split: Array length =', Array.isArray(res2) ? res2.length : 'Not array');
if (Array.isArray(res2)) {
  res2.forEach((item, idx) => console.log(`Bubble ${idx + 1}: has_media=${item.has_media}, text=${item.text}`));
}
