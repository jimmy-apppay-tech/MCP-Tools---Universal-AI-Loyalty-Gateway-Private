const fs = require('fs');

const code = fs.readFileSync('scripts/updated_member_classifier_v13.js', 'utf-8');

function createRunner(profileLockedFields = ['contact', 'birthday']) {
  const sharedSessions = {};
  return function run(userText) {
    const $ = (nodeName) => {
      if (nodeName === 'Extract Dynamic User') {
        return { item: { json: { userText, senderPhone: '601130516004', timeOfDay: 'morning' } } };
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
          profile_locked_fields: profileLockedFields,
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

console.log('=== TEST 1: Ask "Can i change my birthday?" ===');
const runner1 = createRunner();
const res1 = runner1('Can i change my birthday?');
console.log('isFastPath:', res1.is_fast_path);
console.log('Output:\n' + res1.output);

console.log('\n=== TEST 2: Direct command "Change birthday to 2006-11-21" ===');
const runner2 = createRunner();
const res2 = runner2('Change birthday to 2006-11-21');
console.log('isFastPath:', res2.is_fast_path);
console.log('Output:\n' + res2.output);

console.log('\n=== TEST 3: Ask "show my profile" ===');
const runner3 = createRunner();
const res3 = runner3('show my profile');
console.log('isFastPath:', res3.is_fast_path);
console.log('Output:\n' + res3.output);

console.log('\n=== TEST 4: Editable field "Change my name to Jimmy Shaw" ===');
const runner4 = createRunner();
const res4_step1 = runner4('Change my name to Jimmy Shaw');
console.log('Step 1 isFastPath:', res4_step1.is_fast_path);
console.log('Step 1 Output:\n' + res4_step1.output);

const res4_step2 = runner4('CONFIRM');
console.log('\nStep 2 isFastPath:', res4_step2.is_fast_path);
console.log('Step 2 isProfileUpdate:', res4_step2.is_profile_update);
console.log('Step 2 new_fullname:', res4_step2.new_fullname);
