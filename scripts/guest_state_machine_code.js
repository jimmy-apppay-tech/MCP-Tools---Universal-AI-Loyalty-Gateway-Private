// Dynamic Step-by-Step Guest Registration & Fast-Path Engine
const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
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

// Date parser supporting DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD
const parseBirthdayInput = v => {
  const clean = v.replace(/[^\d\/\-\.]/g, ' ').trim();
  let d, m, y, mt;
  if ((mt = clean.match(/^(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})$/))) {
    d = parseInt(mt[1], 10);
    m = parseInt(mt[2], 10);
    y = parseInt(mt[3], 10);
  } else if ((mt = clean.match(/^(\d{4})[\/\-\.](\d{1,2})[\/\-\.](\d{1,2})$/))) {
    y = parseInt(mt[1], 10);
    m = parseInt(mt[2], 10);
    d = parseInt(mt[3], 10);
  } else {
    return null;
  }
  
  if (m < 1 || m > 12 || d < 1 || d > 31 || y < 1920 || y > new Date().getFullYear()) {
    return null;
  }
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) {
    return null;
  }
  
  const crmDate = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
  const displayDate = `${getOrdinal(d)} ${MONTH_NAMES[m]} ${y}`;
  return { crmDate, displayDate, d, m, y };
};

const YES = /^(?:yes|y|ya|yep|yup|confirm|betul|ok|okay|是|好|确认)$/i;
const NO = /^(?:no|n|nope|cancel|batal|tak|taknak|wrong|salah|不|不要|取消)$/i;
const CANCEL_CMD = /^(?:cancel|batal|exit|stop|quit|keluar|取消)$/i;

let fastOutput = null;
let isFastPath = false;
let isRegistrationSubmit = false;
let regPayload = null;

// Cancel check during registration
if (reg && CANCEL_CMD.test(lower)) {
  delete sd.registrations[phone];
  fastOutput = `Registration cancelled. Feel free to ask about our menu, store locations, or deals anytime! 😊`;
  isFastPath = true;
}

// ---------------------------------------------------------------------------------
// A. IN-PROGRESS REGISTRATION STATE MACHINE
// ---------------------------------------------------------------------------------
else if (reg) {
  reg.ts = NOW; // update activity timestamp
  const step = reg.step;

  // Step 1: Confirm Mobile Number
  if (step === 'confirm_phone') {
    if (YES.test(lower)) {
      reg.step = 'ask_name';
      fastOutput = `Great! What is your *Full Name*? (as per your IC/Passport)`;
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

  // Step 1b: Custom Phone (if not using current WhatsApp number)
  else if (step === 'custom_phone') {
    const cleanP = userText.replace(/\D/g, '');
    if (cleanP.length >= 9 && cleanP.length <= 13) {
      let finalP = cleanP.startsWith('0') ? '60' + cleanP.slice(1) : (cleanP.startsWith('60') ? cleanP : '60' + cleanP);
      reg.data.contact = finalP;
      reg.step = 'ask_name';
      fastOutput = `Linked to *${finalP}*! 👍 What is your *Full Name*? (as per your IC/Passport)`;
      isFastPath = true;
    } else {
      fastOutput = `Please enter a valid mobile number (e.g. 0123456789).`;
      isFastPath = true;
    }
  }

  // Step 2: Name Input
  else if (step === 'ask_name') {
    const cleanName = userText.replace(/[^\p{L}\s.'-]/gu, '').trim();
    if (cleanName.length >= 2 && cleanName.split(/\s+/).length <= 6) {
      reg.data.fullname = cleanName;
      reg.step = 'ask_gender';
      fastOutput = `Nice to meet you, ${cleanName}! 😊\n\nWhat is your *Gender*? (Reply *Male* or *Female*)`;
      isFastPath = true;
    } else {
      fastOutput = `Please enter a valid full name (letters only, e.g. *Ahmad bin Ali*).`;
      isFastPath = true;
    }
  }

  // Step 3: Gender Input
  else if (step === 'ask_gender') {
    if (/^(?:male|m|lelaki|man|男)$/i.test(lower)) {
      reg.data.gender = 'male';
      reg.step = 'ask_birthday';
      fastOutput = `Got it! What is your *Birthday*? (e.g. *1/7/2000* or *15/05/1998*) 🎂`;
      isFastPath = true;
    } else if (/^(?:female|f|perempuan|wanita|woman|女)$/i.test(lower)) {
      reg.data.gender = 'female';
      reg.step = 'ask_birthday';
      fastOutput = `Got it! What is your *Birthday*? (e.g. *1/7/2000* or *15/05/1998*) 🎂`;
      isFastPath = true;
    } else {
      fastOutput = `Please reply with *Male* or *Female*.`;
      isFastPath = true;
    }
  }

  // Step 4: Birthday Input
  else if (step === 'ask_birthday') {
    const b = parseBirthdayInput(userText);
    if (b) {
      reg.temp_birthday = b;
      reg.step = 'confirm_birthday';
      fastOutput = `Just to confirm, is your birthday on *${b.displayDate}*? 🎂\n\nReply *YES* to confirm, or *NO* to re-enter.`;
      isFastPath = true;
    } else {
      fastOutput = `I couldn't read that date. Please enter your birthday like: *1/7/2000* or *DD/MM/YYYY* 🎂`;
      isFastPath = true;
    }
  }

  // Step 4b: Confirm Birthday
  else if (step === 'confirm_birthday') {
    if (YES.test(lower)) {
      reg.data.birthday = reg.temp_birthday.crmDate;
      delete reg.temp_birthday;
      reg.step = 'ask_state';
      fastOutput = `Saved! 📍 Which *State or Region* are you located in? (e.g. Selangor, KL, Penang, Johor, Perak)`;
      isFastPath = true;
    } else {
      reg.step = 'ask_birthday';
      fastOutput = `No problem! What is your birthday? (e.g. *1/7/2000* or *DD/MM/YYYY*) 🎂`;
      isFastPath = true;
    }
  }

  // Step 5: State Input
  else if (step === 'ask_state') {
    const normState = lower.replace(/[^a-z\s]/g, '').trim();
    const code = STATES[normState];
    if (code) {
      const stateName = CODE_TO_NAME[code];
      reg.data.state_code = code;
      reg.data.state = stateName;
      reg.step = 'ask_password';
      fastOutput = `Great, ${stateName}! 🔒 Please choose a *Password* for your member account.`;
      isFastPath = true;
    } else {
      fastOutput = `Please choose one of the Malaysian states: Johor, Kedah, Kelantan, Melaka, Negeri Sembilan, Pahang, Penang, Perak, Perlis, Selangor, Terengganu, Sabah, Sarawak, Kuala Lumpur, Labuan, Putrajaya.`;
      isFastPath = true;
    }
  }

  // Step 6: Password Input
  else if (step === 'ask_password') {
    if (userText.length >= 6) {
      reg.temp_password = userText;
      reg.step = 'confirm_password';
      fastOutput = `Got it! Please enter your *Password again to confirm*.`;
      isFastPath = true;
    } else {
      fastOutput = `Please choose a password with at least 6 characters.`;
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
      fastOutput = `Passwords match! 👍 Do you have a *Referral Code* from a friend?\n\nIf not, just reply *NO* or *SKIP* to finish! 🎁`;
      isFastPath = true;
    } else {
      reg.step = 'ask_password';
      delete reg.temp_password;
      fastOutput = `Passwords did not match! ⚠️ Let's re-enter: please choose your *Password*.`;
      isFastPath = true;
    }
  }

  // Step 7: Referral Code & SUBMIT REGISTRATION
  else if (step === 'ask_referral') {
    if (/^(?:no|skip|none|tiada|takde|tak|无|不)$/i.test(lower)) {
      reg.data.referral_by = '';
    } else {
      reg.data.referral_by = userText.trim().toUpperCase();
    }

    // Trigger direct registration submit
    isRegistrationSubmit = true;
    regPayload = reg.data;
    delete sd.registrations[phone]; // registration complete, clear state
  }
}

// ---------------------------------------------------------------------------------
// B. GUEST GREETINGS & REGISTRATION START
// ---------------------------------------------------------------------------------
else {
  // 1. Welcome Menu (Hi, Hello, Start)
  if (/^(?:hi+|hello+|hey+|hihi+|hai+|hye+|yo+|start|menu|salam)$/i.test(lower)) {
    fastOutput = `Hey! Welcome to Oasis 👋 Feel free to ask about our menu, outlets, or deals.[MSG_SPLIT]Reply *Sign up* anytime to earn points & rewards. How can I help you? 😊`;
    isFastPath = true;
  }

  // 2. Start Step-by-Step Registration
  else if (lower === '1' || /^(join|register|sign up|sign-up|daftar|membership|how to register|registration)$/i.test(lower)) {
    sd.registrations[phone] = {
      step: 'confirm_phone',
      data: { contact: phone },
      ts: NOW
    };
    fastOutput = `Awesome! Let's get you registered in under a minute. 😊\n\nIs *${phone}* your mobile number? (Reply *YES* to use this number, or *NO* to use another)`;
    isFastPath = true;
  }

  // 3. Support Hotline Query
  else if (/^(hotline|support|phone number|call|customer service|tel)$/i.test(lower)) {
    fastOutput = `We do not have a separate phone hotline, but you can message us right here on WhatsApp 24/7! How can I assist you today? 😊`;
    isFastPath = true;
  }
}

return {
  is_fast_path: isFastPath,
  is_registration_submit: isRegistrationSubmit,
  reg_payload: regPayload,
  output: fastOutput,
  userText: userText,
  phone: phone
};
