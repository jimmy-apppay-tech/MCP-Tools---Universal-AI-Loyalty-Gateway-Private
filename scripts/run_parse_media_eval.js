const fs = require('fs');
const code = fs.readFileSync('C:/Users/user/Desktop/Work/Work 3 - MCP for Admin Dashboard/current_n8n_parse_media.js', 'utf8');

const rawOutput = '[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/601130516004_1794374218201.png]\n👤 *Jimmy Diallo*\n• Mobile: 601130516004\n• State: Selangor\n\nScan this at the counter to earn points! ✨';

const mockJson = { output: rawOutput, phone: '601130516004' };
const mock$ = (node) => ({ item: { json: { senderPhone: '601130516004', gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com' } } });

const fn = new Function('_json', '_dollar', 'const $json = _json; const $ = _dollar;\n' + code);
console.log('Result:', fn(mockJson, mock$));
