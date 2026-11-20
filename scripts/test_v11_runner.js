const fs = require('fs');

const code = fs.readFileSync('scripts/updated_member_classifier_v11.js', 'utf-8');

function runTest(userText) {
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
        outlets: [
          { outlet_id: 159, outlet_name: 'PFCC', city: 'Puchong', state: 'Selangor', address: 'Puchong, 57000 Selangor, Malaysia', contact_number: '0173456789' }
        ]
      } } };
    }
    return { item: { json: {} } };
  };
  const $getWorkflowStaticData = () => ({ sessions: {} });
  const fn = new Function('$', '$getWorkflowStaticData', code);
  return fn($, $getWorkflowStaticData);
}

console.log('=== TEST "hi" ===');
console.log(runTest('hi').output);

console.log('\n=== TEST "points" ===');
console.log(runTest('points').output);

console.log('\n=== TEST "vouchers" ===');
console.log(runTest('vouchers').output);
