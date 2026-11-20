import requests
import re

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

# ---------------------------------------------------------
# 1. Update Unified Intent & Registration Classifier
# ---------------------------------------------------------
clf_node = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_js = clf_node['parameters']['jsCode']

new_states_and_birthday_code = r'''// Malaysian States Normalization & Validation (Rich Aliases & Key Cities)
const VALID_STATES = {
  'johor': 'Johor', 'jb': 'Johor', 'johor bahru': 'Johor', 'muar': 'Johor', 'batu pahat': 'Johor', 'kluang': 'Johor',
  'kedah': 'Kedah', 'as': 'Kedah', 'alor setar': 'Kedah', 'sg petani': 'Kedah', 'sungai petani': 'Kedah', 'langkawi': 'Kedah',
  'kelantan': 'Kelantan', 'kb': 'Kelantan', 'kota bharu': 'Kelantan',
  'melaka': 'Melaka', 'malacca': 'Melaka', 'mlk': 'Melaka',
  'negeri sembilan': 'Negeri Sembilan', 'n9': 'Negeri Sembilan', 'ns': 'Negeri Sembilan', 'seremban': 'Negeri Sembilan',
  'pahang': 'Pahang', 'kuantan': 'Pahang', 'cameron': 'Pahang', 'genting': 'Pahang',
  'pulau pinang': 'Pulau Pinang', 'penang': 'Pulau Pinang', 'pg': 'Pulau Pinang', 'georgetown': 'Pulau Pinang', 'butterworth': 'Pulau Pinang',
  'perak': 'Perak', 'ipoh': 'Perak', 'taiping': 'Perak',
  'perlis': 'Perlis', 'kangar': 'Perlis',
  'selangor': 'Selangor', 'sgr': 'Selangor', 'shah alam': 'Selangor', 'pj': 'Selangor', 'petaling jaya': 'Selangor', 'subang': 'Selangor', 'subang jaya': 'Selangor', 'klang': 'Selangor', 'puchong': 'Selangor', 'kajang': 'Selangor', 'cyberjaya': 'Selangor',
  'terengganu': 'Terengganu', 'trg': 'Terengganu', 'kt': 'Terengganu', 'kuala terengganu': 'Terengganu',
  'sabah': 'Sabah', 'kk': 'Sabah', 'kota kinabalu': 'Sabah', 'sandakan': 'Sabah', 'tawau': 'Sabah',
  'sarawak': 'Sarawak', 'kch': 'Sarawak', 'kuching': 'Sarawak', 'miri': 'Sarawak', 'sibu': 'Sarawak', 'bintulu': 'Sarawak',
  'kuala lumpur': 'Kuala Lumpur', 'kl': 'Kuala Lumpur', 'wpkl': 'Kuala Lumpur', 'wilayah persekutuan': 'Kuala Lumpur', 'cheras': 'Kuala Lumpur', 'kepong': 'Kuala Lumpur', 'bangsar': 'Kuala Lumpur',
  'labuan': 'Labuan',
  'putrajaya': 'Putrajaya', 'pjaya': 'Putrajaya'
};

const resolveState = (input) => {
  if (!input) return null;
  const clean = input.toLowerCase().replace(/[^a-z0-9\s]/g, '').trim();
  return VALID_STATES[clean] || null;
};

// Flexible & Robust Real Calendar Birthday Validator (Supports Natural Text e.g. "12 Aug 1995", "Aug 12, 1995", "12th Aug 95")
const parseAndValidateBirthday = (input) => {
  if (!input) return null;
  let s = input.trim().toLowerCase();
  
  // Clean ordinal suffixes: 1st, 2nd, 3rd, 4th -> 1, 2, 3, 4
  s = s.replace(/(\d+)(st|nd|rd|th)\b/g, '$1');

  const monthsMap = {
    'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
    'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6,
    'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
    'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12
  };

  let d = null, m = null, y = null;

  // Pattern A: Day Month Year (e.g. "12 aug 1995", "12-aug-1995", "12/aug/95")
  const mA = s.match(/^(\d{1,2})[\s\-/,]+([a-z]+)[\s\-/,]+(\d{2,4})$/);
  // Pattern B: Month Day Year (e.g. "aug 12 1995", "august 12, 1995")
  const mB = s.match(/^([a-z]+)[\s\-/,]+(\d{1,2})[\s\-/,]+(\d{2,4})$/);

  if (mA && monthsMap[mA[2]]) {
    d = parseInt(mA[1], 10);
    m = monthsMap[mA[2]];
    y = parseInt(mA[3], 10);
  } else if (mB && monthsMap[mB[1]]) {
    m = monthsMap[mB[1]];
    d = parseInt(mB[2], 10);
    y = parseInt(mB[3], 10);
  } else {
    // Standard numeric formats: DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD
    const strNum = s.replace(/[./]/g, '-');
    const dmy = strNum.match(/^(\d{1,2})-(\d{1,2})-(\d{2,4})$/);
    const ymd = strNum.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
    if (dmy) {
      d = parseInt(dmy[1], 10);
      m = parseInt(dmy[2], 10);
      y = parseInt(dmy[3], 10);
    } else if (ymd) {
      y = parseInt(ymd[1], 10);
      m = parseInt(ymd[2], 10);
      d = parseInt(ymd[3], 10);
    }
  }

  if (!d || !m || !y) return null;

  // Two-digit year expansion: 95 -> 1995, 02 -> 2002
  if (y < 100) {
    y += (y >= 25 ? 1900 : 2000);
  }

  const currentYear = new Date().getFullYear();
  if (y < 1920 || y > currentYear) return null;
  if (m < 1 || m > 12) return null;
  if (d < 1 || d > 31) return null;

  // Real JS Date consistency check (checks leap years, 30 vs 31 days)
  const testDate = new Date(y, m - 1, d);
  if (testDate.getFullYear() !== y || testDate.getMonth() !== (m - 1) || testDate.getDate() !== d) {
    return null; // Invalid day for that specific month!
  }

  const mm = String(m).padStart(2, '0');
  const dd = String(d).padStart(2, '0');
  return `${dd}/${mm}/${y}`;
};'''

pattern = r'// Malaysian States Normalization & Validation[\s\S]*?return `\$\{dd\}/\$\{mm\}/\$\{y\}`;[\s\S]*?\};'
match = re.search(pattern, clf_js)
if match:
    clf_node['parameters']['jsCode'] = clf_js[:match.start()] + new_states_and_birthday_code + clf_js[match.end():]
    print("Successfully replaced state and birthday validator in Classifier!")
else:
    print("Warning: Pattern for states/birthday not found in Classifier!")

# ---------------------------------------------------------
# 2. Update Parse Media & Message (Visual Member QR Badge)
# ---------------------------------------------------------
pm_node = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
pm_js = pm_node['parameters']['jsCode']

reg_block_old = r'if \(isFromDirectRegister\) \{[\s\S]*?const failMsg[\s\S]*?return \{ has_media: false, media_url: null, caption: failMsg, text: failMsg, output: failMsg \};[\s\S]*?\}'

reg_block_new = r'''if (isFromDirectRegister) {
  const isSuccess = ($json.status === 'success') || 
                    ($json.status === 'registered') ||
                    ($json.crm_response && $json.crm_response.code === '000') ||
                    ($json.crm_response && $json.crm_response.status === 'success') ||
                    ($json.crm_response && $json.crm_response.user_id) ||
                    ($json.data && $json.data.customer_id);

  if (isSuccess) {
    const memberName = $json.member_name || $json.data?.first_name || $json.data?.name || 'Member';
    const memberId = $json.user_id || $json.data?.customer_id || $json.crm_response?.user_id || '';
    const registeredContact = $json.contact || verifiedPhone;
    
    // Build clean direct media URL for WhatsApp image delivery (Member QR Badge)
    const cleanGatewayOrigin = gatewayBaseUrl.replace(/\/+$/, '');
    const qrMediaUrl = `${cleanGatewayOrigin}/api/v2/member_qr/${registeredContact}_${Date.now()}.png`;

    const successMsg = `🎉 *Welcome to ${brandName}, ${memberName}!*

Your membership account is now active! ✨` +
      (memberId ? `\n🆔 *Member ID*: #${memberId}` : '') +
      `\n📱 *Registered Phone*: +${registeredContact}` +
      `\n💰 *Welcome Bonus*: 100 Points credited` +
      `\n🎟️ *Vouchers*: 1x Welcome Voucher added to your wallet\n\n` +
      `Here is your **Digital Member QR Badge**! Show this at our counter to collect points and enjoy member privileges. 💳\n\n` +
      `Type *Points* or *Menu* anytime to view your rewards! 😊`;

    return {
      has_media: true,
      media_url: qrMediaUrl,
      caption: successMsg,
      text: successMsg,
      output: successMsg
    };
  } else {
    let rawMsg = '';
    if (typeof $json.message === 'string') rawMsg = $json.message;
    if ($json.crm_response && typeof $json.crm_response.message === 'string') rawMsg += ' ' + $json.crm_response.message;
    const failMsg = `We could not complete your registration at this time.\n\nNotice: ${rawMsg || 'Please try again.'}\n\nPlease reply *Sign up* to try again.`;
    return { has_media: false, media_url: null, caption: failMsg, text: failMsg, output: failMsg };
  }
}'''

match_pm = re.search(reg_block_old, pm_js)
if match_pm:
    pm_node['parameters']['jsCode'] = pm_js[:match_pm.start()] + reg_block_new + pm_js[match_pm.end():]
    print("Successfully upgraded Parse Media & Message with Member QR Badge & Welcome Rewards!")
else:
    print("Warning: isFromDirectRegister block not matched in Parse Media & Message!")

# Put back to n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Workflow update status:", res_put.status_code)
