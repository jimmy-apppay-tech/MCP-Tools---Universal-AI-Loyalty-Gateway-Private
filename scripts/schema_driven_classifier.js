// Schema-Driven Universal Registration & Fast-Path Engine
// 100% Dynamic: Automatically adapts to ANY CRM form schema without hardcoding fields!

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const checkMember = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const brandName = checkMember.brand_name || 'our store';
const userText = String(ext.userText || '').trim();
const lower = userText.toLowerCase();
const phone = ext.senderPhone;
const NOW = Date.now();
const TTL = 180000; // 3-minute inactivity timeout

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
  if (mo < 1 || mo > 12 || d < 1 || d > 31) return null;
  const currentYear = new Date().getFullYear();
  if (y < 1920 || y > currentYear - 10) return null;

  const dd = String(d).padStart(2, '0');
  const mm = String(mo).padStart(2, '0');
  const crmDate = `${y}-${mm}-${dd}`;
  const displayDate = `${getOrdinal(d)} ${MONTH_NAMES[mo]} ${y}`;
  return { crmDate, displayDate, d, mo, y };
};

const YES = /^(?:yes|y|ya|yep|yup|confirm|betul|ok|okay|submit|activate|是|好|确认)$/i;
const NO = /^(?:no|n|nope|wrong|salah|cancel|batal|tak|taknak|不|不要|取消)$/i;
const SKIP = /^(?:skip|no|none|tiada|takde|tak|无|不|n)$/i;
const CANCEL_CMD = /^(?:cancel|batal|exit|stop|quit|keluar|取消|nevermind|never mind|nvm)$/i;
const HAS_CANCEL_INTENT = /(?:cancel|come ?back later|stop|quit|nevermind|never mind|don'?t want|tak jadi|tak nak|batal|keluar|取消)/i;
const IS_UNRELATED_QUERY = /(?:promo|deal|discount|offer|promotion|voucher|outlet|location|store|branch|where|menu|open|hours|waktu|lokasi|cawangan)/i;
const IS_WHY_FIELD = /(?:why|what for|for what|need.*|kenapa.*|why.*|tak nak bagi|if i don'?t want)/i;

let fastOutput = null;
let isFastPath = false;
let isRegistrationSubmit = false;
let regPayload = null;

// Helper: Build prompt for the current dynamic field
const buildFieldPrompt = (field) => {
  const name = field.field_name || 'Information';
  const reqText = field.is_required ? '' : ' (Optional — reply *SKIP* if you prefer)';

  // 1. Phone / Contact field
  if (field.field_key === 'contact' || field.type === 'phone') {
    return `Is *${phone}* your preferred mobile number?\n\nReply *YES* to confirm, or enter your preferred number.`;
  }
  // 2. Select field (e.g. Gender, State)
  if (field.type === 'select') {
    if (field.field_key === 'gender') {
      return `What is your *${name}*?${reqText}\n\n1. Male\n2. Female`;
    }
    if (field.field_key === 'state_code' || field.field_key === 'state') {
      return `Which *${name}* are you residing in?${reqText}\n\n(e.g. Selangor, KL, Penang, Johor, Perak, etc.)`;
    }
    return `Please select your *${name}*:${reqText}`;
  }
  // 3. Date field (e.g. Birthday)
  if (field.type === 'date' || field.field_key === 'birthday') {
    return `What is your *${name}*?${reqText} (e.g. *1/7/2000* or *DD/MM/YYYY*)`;
  }
  // 4. Password field
  if (field.type === 'password' && field.field_key !== 'password_confirm') {
    return `Please choose a *${name}* for your account (minimum 6 characters):`;
  }
  // 5. Password confirm field
  if (field.field_key === 'password_confirm') {
    return `Please *re-enter your password* to confirm:`;
  }
  // 6. Generic Text Field (e.g. Full Name, Referral Code, etc.)
  return `What is your *${name}*?${reqText}`;
};

// Helper: Generate Final Review Summary dynamically
const generateDynamicSummary = (r) => {
  const fields = r.fields || [];
  const d = r.data || {};
  let lines = ['Please review your details before we activate your membership:\n'];

  for (const f of fields) {
    if (f.field_key === 'password' || f.field_key === 'password_confirm') continue; // Hide passwords from summary
    const val = d[f.field_key];
    let displayVal = val || 'None';
    if (f.field_key === 'state_code' || f.field_key === 'state') {
      displayVal = CODE_TO_NAME[val] || val || 'None';
    } else if (f.field_key === 'birthday' && r.birthday_display) {
      displayVal = r.birthday_display;
    }
    lines.push(`• ${f.field_name}: *${displayVal}*`);
  }

  lines.push('\nReply *YES* to activate your membership pass, or reply *EDIT* to adjust.');
  return lines.join('\n');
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
else if (reg && !reg.awaiting_password && IS_UNRELATED_QUERY.test(lower)) {
  reg.ts = NOW; // preserve registration draft
  if (/promo|deal|discount|offer|promotion|voucher/i.test(lower)) {
    fastOutput = `We currently offer welcome reward points and member deals!\n\nBy the way, we're currently setting up your membership. Reply with your detail to continue, or reply *Cancel* to stop.`;
  } else if (/outlet|location|store|branch|where|lokasi|cawangan/i.test(lower)) {
    fastOutput = `You can scan your digital member pass at any of our outlets across Malaysia!\n\nWe're currently setting up your membership. Reply with your detail to continue, or reply *Cancel* to stop.`;
  } else {
    fastOutput = `Feel free to ask about our menu or stores anytime!\n\nWe're currently setting up your membership. Reply with your detail to continue, or reply *Cancel* to stop.`;
  }
  isFastPath = true;
}

// ---------------------------------------------------------------------------------
// C. "WHAT FOR?" EXPLANATION INTERCEPTOR
// ---------------------------------------------------------------------------------
else if (reg && IS_WHY_FIELD.test(lower)) {
  reg.ts = NOW;
  const currentField = reg.fields[reg.currentIndex] || {};
  const isReq = currentField.is_required;
  const fieldName = currentField.field_name || 'This';

  if (isReq) {
    fastOutput = `*${fieldName}* is a required field in the registration form to complete your account. Please enter your ${fieldName}, or reply *Cancel* if you prefer not to continue.`;
  } else {
    fastOutput = `*${fieldName}* is optional! You can simply reply *SKIP* to continue to the next step.`;
  }
  isFastPath = true;
}

// ---------------------------------------------------------------------------------
// D. SCHEMA-DRIVEN FORM LOOP (100% DYNAMIC)
// ---------------------------------------------------------------------------------
else if (reg) {
  reg.ts = NOW;
  const currentField = reg.fields[reg.currentIndex];

  // 1. Review Summary Step
  if (reg.is_reviewing) {
    if (YES.test(lower)) {
      isRegistrationSubmit = true;
      regPayload = reg.data;
      delete sd.registrations[phone]; // registration complete, clear state
    } else if (/^(?:edit|change|ubah|modify|restart|semula)$/i.test(lower)) {
      reg.is_reviewing = false;
      reg.currentIndex = 0;
      reg.data = {};
      const firstF = reg.fields[0];
      fastOutput = `Sure, let's update your details from the top.\n\n` + buildFieldPrompt(firstF);
      isFastPath = true;
    } else {
      fastOutput = generateDynamicSummary(reg);
      isFastPath = true;
    }
  }

  // 2. Birthday Confirmation Sub-step
  else if (reg.temp_birthday) {
    if (YES.test(lower)) {
      reg.data.birthday = reg.temp_birthday.crmDate;
      reg.birthday_display = reg.temp_birthday.displayDate;
      delete reg.temp_birthday;
      reg.currentIndex++;
      if (reg.currentIndex < reg.fields.length) {
        fastOutput = `Saved.\n\n` + buildFieldPrompt(reg.fields[reg.currentIndex]);
      } else {
        reg.is_reviewing = true;
        fastOutput = generateDynamicSummary(reg);
      }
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

  // 3. Process Answer for Current Field
  else if (currentField) {
    const key = currentField.field_key;
    const isReq = currentField.is_required;
    let accepted = false;

    // A. Check for optional skip
    if (!isReq && SKIP.test(lower)) {
      reg.data[key] = '';
      accepted = true;
    }

    // B. Phone / Contact Field
    else if (key === 'contact' || currentField.type === 'phone') {
      if (YES.test(lower)) {
        reg.data[key] = phone;
        accepted = true;
      } else {
        const cleanP = userText.replace(/\D/g, '');
        if (cleanP.length >= 9 && cleanP.length <= 13) {
          let finalP = cleanP.startsWith('0') ? '60' + cleanP.slice(1) : (cleanP.startsWith('60') ? cleanP : '60' + cleanP);
          reg.data[key] = finalP;
          accepted = true;
        } else {
          fastOutput = `Is *${phone}* your mobile number? Reply *YES* to confirm, or enter your valid number.`;
          isFastPath = true;
        }
      }
    }

    // C. Select: Gender
    else if (key === 'gender') {
      if (/^(?:1|male|m|lelaki|man|男)$/i.test(lower)) {
        reg.data[key] = 'male';
        accepted = true;
      } else if (/^(?:2|female|f|perempuan|wanita|woman|女)$/i.test(lower)) {
        reg.data[key] = 'female';
        accepted = true;
      } else {
        fastOutput = `Please reply with *1* for Male or *2* for Female.`;
        isFastPath = true;
      }
    }

    // D. Select: State
    else if (key === 'state_code' || key === 'state') {
      let matchedCode = null;
      for (const [name, code] of Object.entries(STATES)) {
        if (lower.includes(name)) {
          matchedCode = code;
          break;
        }
      }
      const stateCode = matchedCode || 'MY-14';
      reg.data.state_code = stateCode;
      reg.data.state = stateCode;
      accepted = true;
    }

    // E. Date: Birthday
    else if (currentField.type === 'date' || key === 'birthday') {
      const b = parseBirthdayInput(userText);
      if (b) {
        reg.temp_birthday = b;
        fastOutput = `Just to confirm, is your birthday on *${b.displayDate}*?\n\nReply *YES* to confirm, or enter a new date (e.g. 1/7/2000).`;
        isFastPath = true;
      } else {
        fastOutput = `Birthday is required. Please enter your birthday like: *1/7/2000* or *DD/MM/YYYY*`;
        isFastPath = true;
      }
    }

    // F. Password
    else if (currentField.type === 'password' && key !== 'password_confirm') {
      if (userText.length >= 6) {
        reg.temp_password = userText;
        reg.data[key] = userText;
        accepted = true;
      } else {
        fastOutput = `Password must be at least 6 characters. Please choose a password:`;
        isFastPath = true;
      }
    }

    // G. Confirm Password
    else if (key === 'password_confirm') {
      if (userText === reg.temp_password) {
        reg.data[key] = userText;
        delete reg.temp_password;
        accepted = true;
      } else {
        // Step back to password
        reg.currentIndex--;
        delete reg.temp_password;
        fastOutput = `Passwords did not match. Let's re-enter: please choose your *Password*:`;
        isFastPath = true;
      }
    }

    // H. Generic text field (Full Name, Referral Code, etc.)
    else {
      const cleanVal = userText.trim();
      if (isReq && cleanVal.length < 2) {
        fastOutput = `Please enter a valid *${currentField.field_name}*.`;
        isFastPath = true;
      } else {
        reg.data[key] = cleanVal;
        accepted = true;
      }
    }

    // Advance to next field if current answer was accepted
    if (accepted) {
      reg.currentIndex++;
      if (reg.currentIndex < reg.fields.length) {
        const nextF = reg.fields[reg.currentIndex];
        // If field is not editable, auto-skip
        if (nextF.is_editable === false) {
          reg.currentIndex++;
        }
        if (reg.currentIndex < reg.fields.length) {
          fastOutput = buildFieldPrompt(reg.fields[reg.currentIndex]);
          isFastPath = true;
        } else {
          reg.is_reviewing = true;
          fastOutput = generateDynamicSummary(reg);
          isFastPath = true;
        }
      } else {
        reg.is_reviewing = true;
        fastOutput = generateDynamicSummary(reg);
        isFastPath = true;
      }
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

  // 2. Start Step-by-Step Registration (Load Dynamic CRM Fields)
  else if (lower === '1' || /^(join|register|sign up|sign-up|daftar|membership|how to register|registration)$/i.test(lower)) {
    // Dynamic fields from CRM Check Member response
    const crmFields = checkMember.registration_fields || [];
    
    // Fallback schema if CRM offline
    const activeFields = crmFields.length > 0 ? crmFields : [
      { field_name: "Full Name", field_key: "fullname", type: "text", is_required: true, is_editable: true },
      { field_name: "Phone Number", field_key: "contact", type: "phone", is_required: true, is_editable: true },
      { field_name: "Gender", field_key: "gender", type: "select", is_required: true, is_editable: true },
      { field_name: "Birthday", field_key: "birthday", type: "date", is_required: true, is_editable: true },
      { field_name: "State", field_key: "state_code", type: "select", is_required: true, is_editable: true },
      { field_name: "Referral code", field_key: "referral_by", type: "text", is_required: false, is_editable: true },
      { field_name: "Password", field_key: "password", type: "password", is_required: true, is_editable: true },
      { field_name: "Confirm Password", field_key: "password_confirm", type: "password", is_required: true, is_editable: true }
    ];

    sd.registrations[phone] = {
      fields: activeFields,
      currentIndex: 0,
      data: {},
      ts: NOW
    };

    const firstField = activeFields[0];
    fastOutput = `Let's get you registered for your digital member pass.\n\n` + buildFieldPrompt(firstField);
    isFastPath = true;
  }

  // 3. Outlets / Locations Fast-Path
  else if (/(?:outlet|location|store|branch|where|address|lokasi|cawangan|分店|地址)/i.test(lower)) {
    fastOutput = `Here is our store location! 🏪\n\n📍 *Flagship Outlet (Wisma City Explorer)*\n🏠 Wisma City Explorer, No. D13-3A, Jalan Persiaran Utama S2-1, Seremban 2, 70300 Seremban, Negeri Sembilan\n⏰ 10:00 AM - 10:00 PM Daily\n📞 +606-601-6110\n🗺️ Google Maps: https://maps.google.com/?q=Wisma+City+Explorer+Seremban+2\n\nReply *Sign up* anytime to get your digital pass and earn points on your visit! ✨`;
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
