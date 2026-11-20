const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync('C:/Users/user/Desktop/Work/Work 3 - MCP for Admin Dashboard/pm_in_155226.js', 'utf8');

const mockInput = {
  output: '[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/11431_Jimmy_Diallo.png]\n👤 *Jimmy Diallo*\n• Mobile: 601130516004\n• State: Selangor\n\nScan this at the counter to earn points! ✨',
  phone: '601130516004'
};
const mockDollar = (name) => ({
  item: {
    json: {
      gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com',
      senderPhone: '601130516004'
    }
  }
});

const sandbox = {
  $json: mockInput,
  $: mockDollar,
  console: console
};
vm.createContext(sandbox);
const result = vm.runInContext(code, sandbox);
console.log('Result from VM:\n', JSON.stringify(result, null, 2));
