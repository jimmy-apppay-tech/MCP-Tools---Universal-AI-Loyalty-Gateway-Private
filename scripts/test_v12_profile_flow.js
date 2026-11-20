const fs = require('fs');

const code = fs.readFileSync('scripts/updated_member_classifier_v12.js', 'utf-8');

function createRunner() {
  const sharedSessions = {};
  return function run(userText) {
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
          brand_name: 'Oasis'
        } } };
      }
      return { item: { json: {} } };
    };
    const $getWorkflowStaticData = () => ({ sessions: sharedSessions });
    const fn = new Function('$', '$getWorkflowStaticData', code);
    return fn($, $getWorkflowStaticData);
  };
}

const runner = createRunner();

console.log('=== STEP 1: "Change my name to Jimmy Shaw" ===');
const res1 = runner('Change my name to Jimmy Shaw');
console.log('isFastPath:', res1.is_fast_path);
console.log('isProfileUpdate:', res1.is_profile_update);
console.log('Output:\n' + res1.output);

console.log('\n=== STEP 2: "CONFIRM" ===');
const res2 = runner('CONFIRM');
console.log('isFastPath:', res2.is_fast_path);
console.log('isProfileUpdate:', res2.is_profile_update);
console.log('new_fullname:', res2.new_fullname);

console.log('\n=== CANCEL TEST: Restart & "CANCEL" ===');
const runnerCancel = createRunner();
runnerCancel('Change my name to Jimmy Shaw');
const resCancel = runnerCancel('CANCEL');
console.log('isFastPath:', resCancel.is_fast_path);
console.log('isProfileUpdate:', resCancel.is_profile_update);
console.log('Output:\n' + resCancel.output);
