const fs = require('fs');

const rawOutput = '[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/601130516004_1794374837923.png]\n👤 *Jimmy Diallo*\n• Mobile: 601130516004\n• State: Selangor\n\nScan this at the counter to earn points! ✨';

const mockJson = { output: rawOutput, phone: '601130516004' };
const mock$ = (node) => {
  if (node === 'Extract Dynamic User') {
    return { item: { json: { senderPhone: '601130516004', gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com' } } };
  }
  return { item: { json: {} } };
};

// Simulation of Parse Media & Message logic
let textStr = String(mockJson.output || '').trim();
let mediaUrl = null;
const mediaMatch = textStr.match(/\[MEDIA_IMAGE:\s*([^\]]+)\]/i);
if (mediaMatch) {
  mediaUrl = mediaMatch[1].trim();
  textStr = textStr.replace(/\[MEDIA_IMAGE:\s*([^\]]+)\]/i, '').trim();
}

console.log('Detected mediaUrl:', mediaUrl);
console.log('Cleaned textStr:\n', textStr);

const base = 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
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

console.log('okUrl(mediaUrl):', okUrl(mediaUrl));
