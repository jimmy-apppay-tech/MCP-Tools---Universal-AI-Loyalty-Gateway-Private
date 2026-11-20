// Schema-Driven Universal Registration & Fast-Path Engine v9
// 100% Dynamic: Zero hardcoding, No links, Rich CRM promo images, Distinct promo vs campaign outputs

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const checkMember = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const brandName = checkMember.brand_name || 'our store';
const timeOfDay = ext.timeOfDay || 'day';
const userText = String(ext.userText || '').trim();
const lower = userText.toLowerCase().replace(/\s+/g, ' ');
const phone = ext.senderPhone;
const NOW = Date.now();
const TTL = 300000; // Registration sessions expire after 5 minutes of inactivity
const campaignsList = checkMember.campaigns || [];
const promotionsList = checkMember.promotions || [];

// Persistent cross-turn memory
const sd = $getWorkflowStaticData('global');
sd.guest_reg ??= {};
for (const [k, s] of Object.entries(sd.guest_reg)) {
  if (NOW - (s.ts || 0) > 600000) delete sd.guest_reg[k];
}
let session = sd.guest_reg[phone] || { stage: 'idle' };
if (session.ts && NOW - session.ts > TTL) {
  delete sd.guest_reg[phone];
  session = { stage: 'idle' };
}

// Dynamic Schema Extraction from CRM Check
const rawFields = checkMember.registration_fields || [];
const dynamicFields = (rawFields.length > 0 ? rawFields : [
  { field_key: 'fullname', field_name: 'Full Name', type: 'text', is_required: true },
  { field_key: 'gender', field_name: 'Gender', type: 'select', is_required: true, options: 'male,female' },
  { field_key: 'birthday', field_name: 'Birthday', type: 'date', is_required: true },
  { field_key: 'state_code', field_name: 'State', type: 'select', is_required: true, options: 'Johor,Kedah,Kelantan,Melaka,Negeri Sembilan,Pahang,Pulau Pinang,Perak,Perlis,Selangor,Terengganu,Sabah,Sarawak,Kuala Lumpur,Labuan,Putrajaya' }
]).filter(f => {
  const k = String(f.field_key || f.field_name || '').toLowerCase();
  return !['contact', 'phone', 'mobile', 'password', 'password_confirm', 'card', 'card_number'].includes(k);
});

const STATES_MAP = {
  'johor': 'MY-01', 'kedah': 'MY-02', 'kelantan': 'MY-03', 'melaka': 'MY-04', 'malacca': 'MY-04',
  'negeri sembilan': 'MY-05', 'pahang': 'MY-06', 'pulau pinang': 'MY-07', 'penang': 'MY-07',
  'perak': 'MY-08', 'perlis': 'MY-09', 'selangor': 'MY-10', 'terengganu': 'MY-11', 'sabah': 'MY-12',
  'sarawak': 'MY-13', 'kuala lumpur': 'MY-14', 'kl': 'MY-14', 'labuan': 'MY-15', 'putrajaya': 'MY-16'
};

const CANCEL_CMD = /^(?:cancel|batal|exit|stop|quit|keluar|取消|nevermind|never mind|nvm)$/i;
const HAS_CANCEL_INTENT = /(?:cancel|come ?back later|stop|quit|nevermind|never mind|don'?t want|tak jadi|tak nak|batal|keluar|取消)/i;
const IS_UNRELATED_QUERY = /(?:promo|deal|discount|offer|promotion|voucher|outlet|location|store|branch|where|menu|open|hours|waktu|lokasi|cawangan)/i;
const IS_WHY_FIELD = /(?:why|what for|for what|need.*|kenapa.*|why.*|tak nak bagi|if i don'?t want)/i;

let fastOutput = null;
let isFastPath = false;
let isRegistrationSubmit = false;
let regPayload = null;

const promptField = (fieldIndex, data) => {
  if (fieldIndex >= dynamicFields.length) {
    session.stage = 'confirm';
    session.ts = NOW;
    sd.guest_reg[phone] = session;
    
    let summary = `📋 *Please verify your details:*\n• *Mobile:* ${phone}\n`;
    for (const f of dynamicFields) {
      const val = session.data[f.field_key] || 'None';
      const disp = f.field_key === 'state_code' ? (session.data.state_display || val) : val;
      summary += `• *${f.field_name}:* ${disp}\n`;
    }
    summary += `\nReply *YES* to confirm and activate your membership, or *Cancel* to stop.`;
    return summary;
  }
  
  const f = dynamicFields[fieldIndex];
  session.stage = 'collecting';
  session.current_field_index = fieldIndex;
  session.ts = NOW;
  sd.guest_reg[phone] = session;
  
  const stepNum = fieldIndex + 1;
  const totalSteps = dynamicFields.length;
  
  if (f.field_key === 'gender') {
    return `Step ${stepNum} of ${totalSteps}:\nWhat is your *gender*? (Reply *Male* or *Female*) 👤`;
  } else if (f.field_key === 'birthday') {
    return `Step ${stepNum} of ${totalSteps}:\nWhat is your *birthday*? (e.g. *1998-05-20* or *20/05/1998*) 🎂`;
  } else if (f.field_key === 'state_code') {
    return `Step ${stepNum} of ${totalSteps}:\nWhich *state or region* are you located in? (e.g. Perak, Selangor, KL, Johor, Penang) 📍`;
  } else {
    return `Step ${stepNum} of ${totalSteps}:\nPlease enter your *${f.field_name}*:`;
  }
};

if (session.stage === 'collecting' || session.stage === 'confirm') {
  if (CANCEL_CMD.test(lower) || (HAS_CANCEL_INTENT.test(lower) && !IS_UNRELATED_QUERY.test(lower))) {
    delete sd.guest_reg[phone];
    fastOutput = `Registration cancelled. Whenever you're ready to join, just reply *Sign up* anytime! Have a great day! 😊`;
    isFastPath = true;
  }
  else if (IS_WHY_FIELD.test(lower)) {
    const f = dynamicFields[session.current_field_index] || {};
    let reason = `We only use this to personalize your member rewards!`;
    if (f.field_key === 'birthday') reason = `We use your birthday to send you exclusive birthday reward vouchers and bonus points during your birthday month! 🎂`;
    else if (f.field_key === 'state_code') reason = `We use your state to notify you about branch promotions and events happening near you! 📍`;
    
    fastOutput = `${reason}\n\n${promptField(session.current_field_index, session.data)}`;
    isFastPath = true;
  }
  else if (session.stage === 'confirm') {
    if (/^(?:yes|y|ya|yep|yup|confirm|betul|ok|okay|submit|activate|是|好|确认)$/i.test(lower)) {
      isRegistrationSubmit = true;
      regPayload = {
        fullname: session.data.fullname || 'New Member',
        contact: phone,
        gender: session.data.gender || 'male',
        birthday: session.data.birthday || '2000-01-01',
        state_code: session.data.state_code || 'MY-14',
        password: 'Password123!',
        password_confirm: 'Password123!'
      };
      for (const [k, v] of Object.entries(session.data)) {
        if (!['state_display'].includes(k)) regPayload[k] = v;
      }
      delete sd.guest_reg[phone];
      fastOutput = null;
      isFastPath = false;
    } else {
      fastOutput = `Please reply *YES* to activate your membership, or reply *Cancel* to stop.`;
      isFastPath = true;
    }
  }
  else if (session.stage === 'collecting') {
    const curIdx = session.current_field_index;
    const curField = dynamicFields[curIdx];
    let val = userText;
    let isValid = true;
    let err = null;
    
    if (curField.field_key === 'fullname') {
      const clean = userText.replace(/['"]/g, '').trim();
      if (clean.length < 2 || /\d{3,}/.test(clean)) {
        isValid = false;
        err = `Please provide a valid name (e.g. *Jimmy Palmer*).`;
      } else {
        val = clean;
      }
    } else if (curField.field_key === 'gender') {
      if (/^(?:m|male|lelaki|man|boy|男)$/i.test(lower)) val = 'male';
      else if (/^(?:f|female|perempuan|wanita|woman|girl|女)$/i.test(lower)) val = 'female';
      else {
        isValid = false;
        err = `Please choose *Male* or *Female*.`;
      }
    } else if (curField.field_key === 'birthday') {
      let bVal = null;
      const m1 = userText.match(/^(\d{4})[-\/\.](\d{1,2})[-\/\.](\d{1,2})$/);
      if (m1) {
        const y = parseInt(m1[1]), m = parseInt(m1[2]), d = parseInt(m1[3]);
        if (m >= 1 && m <= 12 && d >= 1 && d <= 31 && y >= 1900 && y <= new Date().getFullYear()) {
          bVal = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
        }
      }
      const m2 = userText.match(/^(\d{1,2})[-\/\.](\d{1,2})[-\/\.](\d{4})$/);
      if (m2) {
        const d = parseInt(m2[1]), m = parseInt(m2[2]), y = parseInt(m2[3]);
        if (m >= 1 && m <= 12 && d >= 1 && d <= 31 && y >= 1900 && y <= new Date().getFullYear()) {
          bVal = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
        }
      }
      if (bVal) val = bVal;
      else {
        isValid = false;
        err = `Please provide a valid date format like *YYYY-MM-DD* (e.g. *1998-05-20*).`;
      }
    } else if (curField.field_key === 'state_code') {
      let foundCode = null;
      let foundName = null;
      for (const [k, code] of Object.entries(STATES_MAP)) {
        if (lower === k || lower.includes(k)) {
          foundCode = code;
          foundName = k.charAt(0).toUpperCase() + k.slice(1);
          break;
        }
      }
      if (foundCode) {
        val = foundCode;
        session.data.state_display = foundName;
      } else {
        isValid = false;
        err = `Please choose a valid state (e.g. Perak, Selangor, KL, Johor, Penang).`;
      }
    }
    
    if (!isValid) {
      fastOutput = `${err}\n\n${promptField(curIdx, session.data)}`;
      isFastPath = true;
    } else {
      session.data[curField.field_key] = val;
      session.current_field_index = curIdx + 1;
      fastOutput = promptField(session.current_field_index, session.data);
      isFastPath = true;
    }
  }
}
else {
  // 1. Guest Registration Trigger
  if (/(?:register|sign ?up|join|daftar|become a member|membership|开户|注册)/i.test(lower)) {
    session = { stage: 'collecting', current_field_index: 0, data: {}, ts: NOW };
    sd.guest_reg[phone] = session;
    fastOutput = `Welcome to *${brandName}*! 🎉 Let's get your membership set up in just a few quick steps.\n\n${promptField(0, session.data)}`;
    isFastPath = true;
  }
  
  // 2. Greetings Fast-Path
  else if (/^(?:(?:hi+|hello+|hey+|hai+|hye+|yo+|hola|salam|morning|good morning|afternoon|good afternoon|evening|good evening)(?: there)?|你好|哈罗)$/i.test(lower)) {
    const greeting = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = `${greeting}! 🌟 Welcome to *${brandName}*.\n\nEnjoy member perks, reward points, and exclusive vouchers with us! Reply *Sign up* anytime to register in less than a minute.\n\nHow can I help you today? Feel free to ask about our store locations or ongoing promotions!`;
    isFastPath = true;
  }

  // 3. Outlets / Locations Dynamic Routing (Zero hardcoding, prompt location)
  else if (/(?:outlet|location|store|branch|where|address|lokasi|cawangan|分店|地址)/i.test(lower)) {
    const outlets = checkMember.outlets || [];
    const stateQuestion = `Tell me your current area or city, and I'll find the nearest branch for you! 📍\n\nReply *Sign up* anytime to get your digital pass and earn points on your visit! ✨`;

    if (outlets.length > 0) {
      const list = outlets.map((o, idx) => `📍 *${o.outlet_name || 'Store #' + (idx+1)}*\n🏠 ${o.address || ''}\n⏰ ${o.operating_hours || '10:00 AM - 10:00 PM'}\n📞 ${o.contact_number || ''}`).join('\n\n');
      fastOutput = `Here are our store locations! 🏪\n\n${list}\n\n${stateQuestion}`;
    } else {
      fastOutput = `Here is our store directory! 🏪\n\n${stateQuestion}`;
    }
    isFastPath = true;
  }

  // 4. Distinct Campaign Routing (Zero hardcoding, with promo image)
  else if (/(?:campaign|campaigns|kempen|活动)/i.test(lower)) {
    const campItems = [];
    let promoImg = null;
    campaignsList.forEach(c => {
      campItems.push(`🎯 *${c.title}*`);
      if (!promoImg && c.image_url) promoImg = c.image_url;
    });
    const dealsText = campItems.length > 0 ? campItems.join('\n') : `Check back soon for upcoming member campaigns!`;
    const mediaPrefix = promoImg ? `[MEDIA_IMAGE: ${promoImg}]\n` : '';
    fastOutput = `${mediaPrefix}Here are our latest ongoing campaigns! 🎯\n\n${dealsText}\n\nReply *Sign up* anytime to join our club and start earning points! 😊`;
    isFastPath = true;
  }

  // 5. Distinct Monthly Promotion Routing (Zero hardcoding, with promo image)
  else if (/(?:promo|deal|discount|offer|promotion|voucher|baucar|diskaun|promosi|促销)/i.test(lower)) {
    const promoItems = [];
    let promoImg = null;
    promotionsList.forEach(p => {
      promoItems.push(`🎁 *${p.title}*${p.subtitle ? ` — ${p.subtitle}` : ''}`);
      if (!promoImg && p.image_url) promoImg = p.image_url;
    });
    const dealsText = promoItems.length > 0 ? promoItems.join('\n') : `Check back soon for upcoming monthly promotions!`;
    const mediaPrefix = promoImg ? `[MEDIA_IMAGE: ${promoImg}]\n` : '';
    fastOutput = `${mediaPrefix}Here are our latest monthly promotions! 🎁\n\n${dealsText}\n\nReply *Sign up* anytime to claim your welcome rewards! 😊`;
    isFastPath = true;
  }
}

return {
  userText,
  phone,
  output: fastOutput,
  fastOutput,
  is_fast_path: isFastPath,
  isFastPath,
  isRegistrationSubmit,
  reg_payload: regPayload
};
