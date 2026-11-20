const fs = require('fs');
const code = fs.readFileSync('C:/Users/user/Desktop/Work/Work 3 - MCP for Admin Dashboard/exec_155186_pm_code.txt', 'utf8');

const rawOutput = '[MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/601130516004_1794374218201.png]\n👤 *Jimmy Diallo*\n• Mobile: 601130516004\n• State: Selangor\n\nScan this at the counter to earn points! ✨';

const mockJson = {
  is_fast_path: true,
  isFastPath: true,
  is_profile_update: false,
  updated_field: null,
  new_fullname: null,
  newState: null,
  new_state: null,
  new_state_display: null,
  newBirthday: null,
  new_birthday: null,
  output: rawOutput,
  text: rawOutput,
  phone: '601130516004',
  member_name: 'Jimmy Diallo',
  point_balance: 20,
  cash_rebate_value: 'RM 0.20',
  vouchers_count: 1,
  birthday: '2006-11-21',
  state: 'Selangor',
  state_display: 'Selangor',
  brand_name: 'Oasis',
  userText: 'can show qr?'
};

const mock$ = (node) => {
  if (node === 'Extract Dynamic User') {
    return {
      item: {
        json: {
          senderPhone: '601130516004',
          senderName: 'Guest',
          gatewayBaseUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com',
          userText: 'can show qr?',
          messageId: 'wamid.HBgMNjAxMTMwNTE2MDA0FQIAEhgWM0VCMEQ0NEQ5RTY3MEQ5NDc1QkY1QwA=',
          currentHour: 13,
          currentMonth: 11,
          timeOfDay: 'afternoon',
          mealContext: 'lunch / tea-time treat',
          gatewayUrl: 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/mcp_runner'
        }
      }
    };
  }
  return { item: { json: {} } };
};

const fn = new Function('_json', '_dollar', 'const $json = _json; const $ = _dollar;\n' + code);
const res = fn(mockJson, mock$);
console.log('Simulation Result:\n', JSON.stringify(res, null, 2));
