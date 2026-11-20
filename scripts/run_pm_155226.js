const fs = require('fs');
const code = fs.readFileSync('C:/Users/user/Desktop/Work/Work 3 - MCP for Admin Dashboard/pm_in_155226.js', 'utf8');

const rawOutput = '[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/11431_Jimmy_Diallo.png]\n👤 *Jimmy Diallo*\n• Mobile: 601130516004\n• State: Selangor\n\nScan this at the counter to earn points! ✨';

const mockJson = {
  output: rawOutput,
  phone: '601130516004'
};

const mockDollar = (node) => {
  if (node === 'Extract Dynamic User') {
    return {
      item: {
        json: {
          senderPhone: '601130516004',
          gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com'
        }
      }
    };
  }
  return { item: { json: {} } };
};

global['$json'] = mockJson;
global['$'] = mockDollar;

const fn = new Function(code);
console.log('Result:', fn());
