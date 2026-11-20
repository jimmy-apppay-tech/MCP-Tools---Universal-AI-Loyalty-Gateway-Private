const fs = require('fs');
const code = fs.readFileSync('scripts/updated_parse_media_v15.js', 'utf8');

const rawOutput = '[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/11431_Jimmy_Diallo.png]\n👤 *Jimmy Diallo*\n• Mobile: 601130516004\n• State: Selangor\n\nScan this at the counter to earn points! ✨';

const mockJson = { output: rawOutput, phone: '601130516004' };
const mockDollar = (node) => ({ item: { json: { senderPhone: '601130516004', gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com' } } });

global['$json'] = mockJson;
global['$'] = mockDollar;

const fn = new Function(code);
console.log('Result:', fn());
