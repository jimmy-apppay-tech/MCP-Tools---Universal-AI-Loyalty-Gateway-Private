// Dynamic Step-by-Step Guest Registration & Fast-Path Engine
const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const brandName = $('Check Member In CRM').item?.json?.brand_name || 'our store';
const userText = String(ext.userText || '').trim();
const lower = userText.toLowerCase();
const phone = ext.senderPhone;
const NOW = Date.now();
const TTL = 180000; // 3-minute inactivity timeout for in-progress registration

// Access global static data
const sd = $getWorkflowStaticData('global');
sd.registrations = sd.registrations || {};

// Clean up expired registrations
for (const [p, reg] of Object.entries(sd.registrations)) {
  if (NOW - (reg.ts || 0) > TTL) {
    delete sd.registrations[p];
  }
}

let reg = sd.registrations[phone] || null;

// Helpers: Malaysian States mapping
const STATES = {
  'johor': 'MY-01', 'kedah': 'MY-02', 'kelantan': 'MY-03', 'melaka': 'MY-04', 'malacca': 'MY-04',
  'negeri sembilan': 'MY-05', 'pahang': 'MY-06', 'pulau pinang': 'MY-07', 'penang': 'MY-07',
  'perak': 'MY-08', 'perlis': 'MY-09', 'selangor': 'MY-10', 'terengganu': 'MY-11', 'sabah': 'MY-12',
  'sarawak': 'MY-13', 'kuala lumpur': 'MY-14', 'kl': 'MY-14', 'labuan': 'MY-15', 'putrajaya': 'MY-16'
};
const CODE_TO_NAME = {
  'MY-01': 'Johor', 'MY-02': 'Kedah', 'MY-03': 'Kelantan', 'MY-04': 'Melaka', 'MY-05': 'Negeri Sembilan',
  'MY-06': 'Pahang', 'MY-07': 'Pulau Pinang', 'MY-08': 'Perak', 'MY-09': 'Perlis', 'MY-10': 'Selangor',
  'MY-11': 'Terengganu', 'MY-12': 'Sabah', 'MY-13': 'Sarawak', 'MY-14': 'Kuala Lumpur',
  'MY-15': 'Labuan', 'MY-16': 'Putrajaya'
};

const MONTH_NAMES = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const getOrdinal = n => {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};

// Date Parser: DD/MM/YYYY or D/M/YYYY or DD-MM-YYYY
const parseBirthdayInput = input => {
  const str = String(input || '').trim();
  const m = str.match(/^(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})$/);
  if (!m) return null;
  const d = parseInt(m[1], 10);
  const mo = parseInt(m[2], 10);
  const y = parseInt(m[3], 10);
  
  if (mo < 1 || mo > 12) return null;
  if (d < 1 || d > 31) return null;
  const currentYear = new Date().getFullYear();
  if (y < 1920 || y > currentYear - 10) return null; // must be realistic birth year

  const dd = String(d).padStart(2, '0');
  const mm = String(mo).padStart(2, '0');
  const crmDate = `${y}-${mm}-${dd}`;
  const displayDate = `${getOrdinal(d)} ${MONTH_NAMES[mo]} ${y}`;
  return { crmDate, displayDate, d, mo, y };
};

const YES = /^(?:yes|y|ya|yep|yup|confirm|betul|ok|okay|submit|activate|是|好|确认)$/i;
const NO = /^(?:no|n|nope|wrong|salah|cancel|batal|tak|taknak|不|不要|取消)$/i;
const CANCEL_CMD = /^(?:cancel|batal|exit|stop|quit|keluar|取消|nevermind|never mind|nvm)$/i;
const HAS_CANCEL_INTENT = /(?:cancel|come ?back later|stop|quit|nevermind|never mind|don'?t want|tak jadi|tak nak|batal|keluar|取消)/i;

// Unrelated question check
const IS_UNRELATED_QUERY = /(?:promo|deal|discount|offer|promotion|voucher|outlet|location|store|branch|where|menu|open|hours|waktu|lokasi|cawangan)/i;
const IS_WHY_BIRTHDAY = /(?:why|what for|for what|need.*birth|kenapa.*birth|kenapa.*tarikh|why.*date|why.*birthday|tak nak bagi|if i don'?t want)/i;

let fastOutput = null;
let isFastPath = false;
let isRegistrationSubmit = false;
let regPayload = null;

// Helper to generate the Review Summary text
const generateSummary = r => {
  const d = r.data || {};
  const bdayDisplay = r.birthday_display || d.birthday || 'Not set';
  const stateDisplay = CODE_TO_NAME[d.state_code] || d.state || 'Not set';
  const refDisplay = d.referral_by ? d.referral_by : 'None';
  const genderDisplay = d.gender === 'female' ? 'Female' : 'Male';

  return `Please review your details before we activate your membership:\n\n• Name: *${d.fullname}*\n• Mobile: *${d.contact}*\n• Gender: *${genderDisplay}*\n• Birthday: *${bdayDisplay}*\n• State: *${stateDisplay}*\n• Referral Code: *${refDisplay}*\n\nReply *YES* to activate your membership pass, or reply *EDIT* to adjust.`;
};

// ---------------------------------------------------------------------------------
// A. CANCELLATION CHECK
// ---------------------------------------------------------------------------------
if (reg && (CANCEL_CMD.test(lower) || HAS_CANCEL_INTENT.test(lower))) {
  delete sd.registrations[phone];
  fastOutput = `Registration cancelled. Feel free to ask about our menu, store locations, or deals anytime.`;
  isFastPath = true;
}

// ---------------------------------------------------------------------------------
// B. UNRELATED QUESTION INTERCEPTOR MID-REGISTRATION
// ---------------------------------------------------------------------------------
else if (reg && reg.step !== 'ask_password' && reg.step !== 'confirm_password' && IS_UNRELATED_QUERY.test(lower)) {
  reg.ts = NOW; // preserve registration draft
  if (/promo|deal|discount|offer|promotion|voucher/i.test(lower)) {
    fastOutput = `We currently offer welcome reward points and exclusive vouchers for all active members!\n\nBy the way, we're currently setting up your membership. Reply with your detail to continue, or reply *Cancel* to stop.`;
  } else if (/outlet|location|store|branch|where|lokasi|cawangan/i.test(lower)) {
    fastOutput = `You can scan your digital member pass at any of our outlets across Malaysia!\n\nWe're currently setting up your membership. Reply with your detail to continue, or reply *Cancel* to stop.`;
  } else {
    fastOutput = `Feel free to ask about our menu or stores anytime!\n\nWe're currently setting up your membership. Reply with your detail to continue, or reply *Cancel* to stop.`;
  }
  isFastPath = true;
}

// ---------------------------------------------------------------------------------
// C. "WHAT FOR?" EXPLANATION INTERCEPTOR FOR BIRTHDAY
// ---------------------------------------------------------------------------------
else if (reg && reg.step === 'ask_birthday' && IS_WHY_BIRTHDAY.test(lower)) {
  reg.ts = NOW;
  fastOutput = `Birthday is a required field in the registration form to complete your account. Please enter your birthday (e.g. *1/7/2000*), or reply *Cancel* if you prefer not to continue.`;
  isFastPath = true;
}

// ---------------------------------------------------------------------------------
// D. IN-PROGRESS REGISTRATION STATE MACHINE
// ---------------------------------------------------------------------------------
else if (reg) {
  reg.ts = NOW; // update activity timestamp
  const step = reg.step;

  // Step 1: Confirm Mobile Number
  if (step === 'confirm_phone') {
    if (YES.test(lower)) {
      reg.step = 'ask_name';
      fastOutput = `Great! What is your *Full Name*?`;
      isFastPath = true;
    } else if (NO.test(lower)) {
      reg.step = 'custom_phone';
      fastOutput = `No problem! What mobile number should we link your membership to? (e.g. 0123456789)`;
      isFastPath = true;
    } else {
      fastOutput = `Is *${reg.data.contact}* your mobile number? Please reply *YES* or *NO*.`;
      isFastPath = true;
    }
  }

  // Step 1b: Custom Phone
  else if (step === 'custom_phone') {
    const cleanP = userText.replace(/\D/g, '');
    if (cleanP.length >= 9 && cleanP.length <= 13) {
      let finalP = cleanP.startsWith('0') ? '60' + cleanP.slice(1) : (cleanP.startsWith('60') ? cleanP : '60' + cleanP);
      reg.data.contact = finalP;
      reg.step = 'ask_name';
      fastOutput = `Linked to *${finalP}*. What is your *Full Name*?`;
      isFastPath = true;
    } else {
      fastOutput = `Please enter a valid mobile number (e.g. 0123456789).`;
      isFastPath = true;
    }
  }

  // Step 2: Full Name
  else if (step === 'ask_name') {
    const cleanName = userText.replace(/[^\p{L}\s.'-]/gu, '').trim();
    if (cleanName.length >= 2) {
      reg.data.fullname = cleanName;
      reg.step = 'ask_gender';
      fastOutput = `Nice to meet you, *${cleanName}*.\n\nWhat is your *Gender*?\n\n1. Male\n2. Female`;
      isFastPath = true;
    } else {
      fastOutput = `Please enter a valid name (at least 2 letters).`;
      isFastPath = true;
    }
  }

  // Step 3: Gender
  else if (step === 'ask_gender') {
    if (/^(?:1|male|m|lelaki|man|男)$/i.test(lower)) {
      reg.data.gender = 'male';
      reg.step = 'ask_birthday';
      fastOutput = `Got it. What is your *Birthday*? (e.g. *1/7/2000* or *15/05/1998*)`;
      isFastPath = true;
    } else if (/^(?:2|female|f|perempuan|wanita|woman|女)$/i.test(lower)) {
      reg.data.gender = 'female';
      reg.step = 'ask_birthday';
      fastOutput = `Got it. What is your *Birthday*? (e.g. *1/7/2000* or *15/05/1998*)`;
      isFastPath = true;
    } else {
      fastOutput = `Please reply with *1* for Male or *2* for Female.`;
      isFastPath = true;
    }
  }

  // Step 4: Birthday Input
  else if (step === 'ask_birthday') {
    const b = parseBirthdayInput(userText);
    if (b) {
      reg.temp_birthday = b;
      reg.step = 'confirm_birthday';
      fastOutput = `Just to confirm, is your birthday on *${b.displayDate}*?\n\nReply *YES* to confirm, or enter a new date (e.g. 1/7/2000).`;
      isFastPath = true;
    } else {
      fastOutput = `I couldn't read that date. Please enter your birthday like: *1/7/2000* or *DD/MM/YYYY*`;
      isFastPath = true;
    }
  }

  // Step 4b: Confirm Birthday
  else if (step === 'confirm_birthday') {
    if (YES.test(lower)) {
      reg.data.birthday = reg.temp_birthday.crmDate;
      reg.birthday_display = reg.temp_birthday.displayDate;
      delete reg.temp_birthday;
      reg.step = 'ask_state';
      fastOutput = `Saved. Which *State or Region* are you located in? (e.g. Selangor, KL, Penang, Johor, Perak)`;
      isFastPath = true;
    } else {
      const b = parseBirthdayInput(userText);
      if (b) {
        reg.temp_birthday = b;
        fastOutput = `Just to confirm, is your birthday on *${b.displayDate}*?\n\nReply *YES* to confirm.`;
        isFastPath = true;
      } else {
        fastOutput = `Please enter your birthday in day/month/year format (e.g. *1/7/2000*).`;
        isFastPath = true;
      }
    }
  }

  // Step 5: State / Region
  else if (step === 'ask_state') {
    let matchedCode = null;
    for (const [name, code] of Object.entries(STATES)) {
      if (lower.includes(name)) {
        matchedCode = code;
        break;
      }
    }
    const stateCode = matchedCode || 'MY-14'; // Default to KL if unrecognized
    const stateName = CODE_TO_NAME[stateCode] || 'Kuala Lumpur';
    reg.data.state_code = stateCode;
    reg.data.state = stateCode;
    reg.step = 'ask_password';
    fastOutput = `State set to *${stateName}*.\n\nPlease create a *Password* for your account (minimum 6 characters).`;
    isFastPath = true;
  }

  // Step 6: Password
  else if (step === 'ask_password') {
    if (userText.length >= 6) {
      reg.temp_password = userText;
      reg.step = 'confirm_password';
      fastOutput = `Please *re-enter your password* to confirm:`;
      isFastPath = true;
    } else {
      fastOutput = `Your password must be at least 6 characters. Please choose a password:`;
      isFastPath = true;
    }
  }

  // Step 6b: Confirm Password
  else if (step === 'confirm_password') {
    if (userText === reg.temp_password) {
      reg.data.password = userText;
      reg.data.password_confirm = userText;
      delete reg.temp_password;
      reg.step = 'ask_referral';
      fastOutput = `Passwords match.\n\nDo you have a *Referral Code* from a friend?\n\nIf not, reply *SKIP* to continue.`;
      isFastPath = true;
    } else {
      reg.step = 'ask_password';
      delete reg.temp_password;
      fastOutput = `Passwords did not match. Let's re-enter: please choose your *Password*:`;
      isFastPath = true;
    }
  }

  // Step 7: Referral Code -> Show Final Review Summary
  else if (step === 'ask_referral') {
    if (/^(?:no|skip|none|tiada|takde|tak|无|不|n)$/i.test(lower)) {
      reg.data.referral_by = '';
    } else {
      reg.data.referral_by = userText.trim().toUpperCase();
    }
    reg.step = 'review_summary';
    fastOutput = generateSummary(reg);
    isFastPath = true;
  }

  // Step 8: Final Review Summary Confirmation
  else if (step === 'review_summary') {
    if (YES.test(lower)) {
      // User confirmed! Submit to CRM
      isRegistrationSubmit = true;
      regPayload = reg.data;
      delete sd.registrations[phone]; // registration complete, clear state
    } else if (/^(?:edit|change|ubah|modify|restart|semula)$/i.test(lower)) {
      reg.step = 'ask_name';
      fastOutput = `Sure, let's update your details from the top. What is your *Full Name*?`;
      isFastPath = true;
    } else {
      fastOutput = generateSummary(reg);
      isFastPath = true;
    }
  }
}

// ---------------------------------------------------------------------------------
// E. GUEST GREETINGS & REGISTRATION START
// ---------------------------------------------------------------------------------
else {
  // 1. Welcome Menu (Hi, Hello, Start)
  if (/^(?:hi+|hello+|hey+|hihi+|hai+|hye+|yo+|start|menu|salam)$/i.test(lower)) {
    fastOutput = `Hey! Welcome to ${brandName} 👋 Feel free to ask about our menu, outlets, or deals.[MSG_SPLIT]Reply *Sign up* anytime to earn points & rewards. How can I help you?`;
    isFastPath = true;
  }

  // 2. Start Step-by-Step Registration
  else if (lower === '1' || /^(join|register|sign up|sign-up|daftar|membership|how to register|registration)$/i.test(lower)) {
    sd.registrations[phone] = {
      step: 'confirm_phone',
      data: { contact: phone },
      ts: NOW
    };
    fastOutput = `Let's get you registered for your digital member pass.\n\nIs *${phone}* your WhatsApp mobile number?\n\nReply *YES* to confirm, or enter your preferred number.`;
    isFastPath = true;
  }

  // 3. Outlets / Locations Fast-Path
  else if (/(?:outlet|location|store|branch|where|address|lokasi|cawangan)/i.test(lower)) {
    fastOutput = `We have convenient outlets across Malaysia! Feel free to visit us anytime.\n\nReply *Sign up* to activate your digital member pass and earn points on your visit!`;
    isFastPath = true;
  }

  // 4. Promotions / Vouchers Fast-Path
  else if (/(?:promo|deal|discount|offer|promotion|voucher|baucar|diskaun)/i.test(lower)) {
    fastOutput = `New members enjoy exclusive reward points and member deals!\n\nReply *Sign up* to activate your membership and claim rewards today.`;
    isFastPath = true;
  }
}

// Return standard router payload
return {
  userText,
  phone,
  fastOutput,
  isFastPath,
  isRegistrationSubmit,
  reg_payload: regPayload
};
