// Format Update Reply v12: Strict CRM-Verified Response
const CODE_TO_NAME = {
  'MY-01': 'Johor', 'MY-02': 'Kedah', 'MY-03': 'Kelantan', 'MY-04': 'Melaka', 'MY-05': 'Negeri Sembilan',
  'MY-06': 'Pahang', 'MY-07': 'Pulau Pinang', 'MY-08': 'Perak', 'MY-09': 'Perlis', 'MY-10': 'Selangor',
  'MY-11': 'Terengganu', 'MY-12': 'Sabah', 'MY-13': 'Sarawak', 'MY-14': 'Kuala Lumpur',
  'MY-15': 'Labuan', 'MY-16': 'Putrajaya'
};
const showState = s => CODE_TO_NAME[String(s || '').toUpperCase()] || s || '-';

const classifier = $('Instant Intent Classifier').item?.json || $('Instant Intent Classifier').first?.()?.json || {};
const field = classifier.updated_field || 'Profile';
const phone = $('Extract Dynamic User').item?.json?.senderPhone || $('Extract Dynamic User').first?.()?.json?.senderPhone;
const crm = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const res = $json || {};
const sd = $getWorkflowStaticData('global');

// Clean up pending questions and sessions
if (sd.members) delete sd.members[phone];
if (sd.sessions) delete sd.sessions[phone];

// Zero leak: If gateway failed or CRM verification failed, NEVER claim success!
if (res.status !== 'success') {
  console.error('[loyalty-bot] profile update failed:', JSON.stringify(res).slice(0, 500));
  return {
    output: `⚠️ Sorry, ${crm.member_name || 'there'} — we couldn't update your ${field} in the system right now. Your profile remains unchanged.`
  };
}

const latest = res.latest_profile || {};
const name = latest.fullname || classifier.new_fullname || crm.member_name || 'Member';
const birthday = latest.birthday || classifier.new_birthday || crm.birthday || '-';
const state = latest.state || classifier.new_state_display || showState(latest.state || crm.state);

return {
  output: `✅ *Done, ${name}! Your ${field} has been updated and confirmed in our system.* 😊[MSG_SPLIT]👤 *Updated Profile:*\n• Full Name: ${name}\n• Mobile: ${phone}\n• Birthday: ${birthday}\n• State / Region: ${state}`
};
