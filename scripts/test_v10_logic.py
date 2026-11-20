import subprocess
import json

# Let's run a node script that tests the js code
test_js = """
const fs = require('fs');

const code = fs.readFileSync('scripts/updated_member_classifier_v10.js', 'utf-8');

function runTest(userText, outlets = []) {
  const $ = (nodeName) => {
    if (nodeName === 'Extract Dynamic User') {
      return { item: { json: { userText, senderPhone: '601130516004', timeOfDay: 'morning' } } };
    }
    if (nodeName === 'Check Member In CRM') {
      return { item: { json: {
        status: 'already_registered',
        member_name: 'Jimmy Carrick',
        point_balance: 20,
        cash_rebate_value: 'RM 0.20',
        vouchers_count: 1,
        state: 'MY-10',
        brand_name: 'Oasis',
        outlets: outlets
      } } };
    }
    return { item: { json: {} } };
  };
  const $getWorkflowStaticData = () => ({ sessions: {} });
  
  // Wrap code in function
  const fn = new Function('$', '$getWorkflowStaticData', code);
  return fn($, $getWorkflowStaticData);
}

const mockOutlets = [
  { outlet_id: 159, outlet_name: 'PFCC', city: 'Puchong', state: 'Selangor', address: 'Puchong, 57000 Selangor, Malaysia', contact_number: '0173456789' },
  { outlet_id: 158, outlet_name: 'starville', city: 'Subang', state: 'Selangor', address: 'Subang, 57000 Selangor, Malaysia', contact_number: '1234567890' }
];

console.log('=== TEST 1: \"hi\" ===');
const res1 = runTest('hi', mockOutlets);
console.log('FastPath:', res1.is_fast_path);
console.log('Output:\n' + res1.output);

console.log('\\n=== TEST 2: \"any nearest outlet?\" ===');
const res2 = runTest('any nearest outlet?', mockOutlets);
console.log('FastPath:', res2.is_fast_path);
console.log('Output:\n' + res2.output);

console.log('\\n=== TEST 3: \"i now at puchong\" ===');
const res3 = runTest('i now at puchong', mockOutlets);
console.log('FastPath:', res3.is_fast_path);
console.log('Output:\n' + res3.output);
"""

with open('scripts/test_v10_runner.js', 'w', encoding='utf-8') as f:
    f.write(test_js)
