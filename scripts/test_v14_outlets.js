const fs = require('fs');

const code = fs.readFileSync('scripts/updated_member_classifier_v14.js', 'utf-8');

const sampleOutlets = [
  {
    outlet_id: 132,
    outlet_name: 'aaa',
    address: 'aaa, aaa, Puchong, 43200 Wilayah Persekutuan Labuan, Malaysia',
    city: 'Puchong',
    state: 'Wilayah Persekutuan Labuan',
    contact_number: '1213231'
  },
  {
    outlet_id: 158,
    outlet_name: 'starville',
    address: 'Subang, Subang, 57000 Selangor, Malaysia',
    city: 'Subang',
    state: 'Selangor',
    contact_number: '1234567890'
  },
  {
    outlet_id: 159,
    outlet_name: 'PFCC',
    address: 'Puchong, Puchong, 57000 Selangor, Malaysia',
    city: 'Puchong',
    state: 'Selangor',
    contact_number: '0173456789'
  }
];

function createRunner() {
  const sharedSessions = {};
  return function run(userText) {
    const $ = (nodeName) => {
      if (nodeName === 'Extract Dynamic User') {
        return { item: { json: { userText, senderPhone: '601130516004', timeOfDay: 'afternoon' } } };
      }
      if (nodeName === 'Check Member In CRM') {
        return { item: { json: {
          status: 'already_registered',
          member_name: 'Jimmy Diallo',
          point_balance: 20,
          cash_rebate_value: 'RM 0.20',
          vouchers_count: 1,
          birthday: '2006-02-20',
          state: 'MY-10',
          brand_name: 'Oasis',
          outlets: sampleOutlets,
          profile_locked_fields: ['contact', 'birthday'],
          profile_fields: [
            { key: 'fullname', name: 'Full Name', is_editable: true },
            { key: 'state_code', name: 'State', is_editable: true },
            { key: 'contact', name: 'Phone Number', is_editable: false },
            { key: 'birthday', name: 'Birthday', is_editable: false }
          ]
        } } };
      }
      return { item: { json: {} } };
    };
    const $getWorkflowStaticData = () => ({ sessions: sharedSessions });
    const fn = new Function('$', '$getWorkflowStaticData', code);
    return fn($, $getWorkflowStaticData);
  };
}

console.log('=== TEST 1: User asks "I wan to know outlet locations" ===');
const runner = createRunner();
const res1 = runner('I wan to know outlet locations');
console.log('Output:\n' + res1.output);

console.log('\n=== TEST 2A: User replies "whole list" ===');
const res2a = runner('whole list');
console.log('Output:\n' + res2a.output);

console.log('\n=== TEST 2B: New conversation, user asks for location then replies "Shah alam" ===');
const runnerB = createRunner();
runnerB('any outlet?');
const res2b = runnerB('Shah alam');
console.log('Output:\n' + res2b.output);

console.log('\n=== TEST 2C: New conversation, user asks for location then replies "Subang" ===');
const runnerC = createRunner();
runnerC('nearest branch');
const res2c = runnerC('Subang');
console.log('Output:\n' + res2c.output);
