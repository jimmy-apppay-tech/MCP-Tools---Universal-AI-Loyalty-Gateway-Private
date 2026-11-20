// Schema-Driven Universal Registration & Fast-Path Engine v10
// 100% Dynamic, Multi-Bubble [MSG_SPLIT], Concise Human Tone, No Links, Rich CRM Images

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const checkMember = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const brandName = checkMember.brand_name || 'Oasis';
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
    const summary = dynamicFields.map(f => {
      const val = data[f.field_key] || (f.field_key === 'state_code' ? data.state_display : '-');
      return `• *${f.field_name}:* ${val}`;
    }).join('\n');
    return `Awesome! Here are your registration details:\n\n${summary}\n• *Mobile:* ${phone}[MSG_SPLIT]Reply *YES* to activate your membership, or *EDIT* to restart. ✏️`;
  }
  
  const f = dynamicFields[fieldIndex];
  const reqText = f.is_required ? '' : ' _(Optional — reply SKIP to skip)_';
  
  if (f.field_key === 'fullname') {
    return `Let's get your digital pass ready! 🎉[MSG_SPLIT]What is your *Full Name*? (letters only)`;
  }
  if (f.field_key === 'gender') {
    return `Got it! What is your gender?[MSG_SPLIT]Reply *1* for Male or *2* for Female.`;
  }
  if (f.field_key === 'birthday') {
    return `When is your birthday? 🎂${reqText}[MSG_SPLIT]Please enter like *YYYY-MM-DD* (e.g. 1995-05-15).`;
  }
  if (f.field_key === 'state_code' || f.field_name?.toLowerCase().includes('state')) {
    return `Which state or region do you live in? 📍${reqText}[MSG_SPLIT]e.g. Selangor, KL, Perak, Johor, Penang.`;
  }
  return `Please provide your *${f.field_name}*${reqText}:`;
};

// Check if currently inside active registration flow
if (session && session.stage && session.stage !== 'idle') {
  session.ts = NOW;

  if (CANCEL_CMD.test(lower) || HAS_CANCEL_INTENT.test(lower)) {
    delete sd.guest_reg[phone];
    fastOutput = `Registration cancelled. Feel free to explore our menu, outlets, or deals anytime! 😊`;
    isFastPath = true;
  }
  else if (session.stage === 'confirm') {
    if (/^(?:yes|y|ya|yep|yup|confirm|betul|ok|okay|是|好|确认)$/i.test(lower)) {
      isRegistrationSubmit = true;
      regPayload = {
        action: 'register',
        fullname: session.data.fullname,
        gender: session.data.gender || 'male',
        birthday: session.data.birthday || '2000-01-01',
        state_code: session.data.state_code || 'MY-10',
        contact: phone,
        password: String(phone).slice(-6),
        password_confirm: String(phone).slice(-6)
      };
      delete sd.guest_reg[phone];
      fastOutput = `🎉 *Welcome to ${brandName}!*[MSG_SPLIT]Your digital membership is now active! Send 'Hi' anytime to check your points and vouchers. ✨`;
      isFastPath = true;
    } else if (/^(?:edit|restart|change|tukar|ubah)$/i.test(lower)) {
      session.current_field_index = 0;
      session.stage = 'collecting';
      session.data = {};
      fastOutput = `No problem, let's start fresh![MSG_SPLIT]${promptField(0, session.data)}`;
      isFastPath = true;
    } else {
      fastOutput = `Reply *YES* to activate your membership pass, or reply *EDIT* to restart. ✏️`;
      isFastPath = true;
    }
  }
  else if (session.stage === 'collecting') {
    const curIdx = session.current_field_index || 0;
    const curField = dynamicFields[curIdx];

    if (/^(?:skip|next|pass|langkau)$/i.test(lower) && !curField.is_required) {
      session.current_field_index = curIdx + 1;
      fastOutput = promptField(session.current_field_index, session.data);
      isFastPath = true;
    } else {
      let val = userText.trim();
      let isValid = true;
      let err = '';

      if (curField.field_key === 'fullname') {
        const cleanName = val.replace(/[^a-zA-Z\s'@\.\-]/g, '').trim();
        if (cleanName.length >= 2 && cleanName.split(' ').length <= 6) {
          val = cleanName;
        } else {
          isValid = false;
          err = `Please provide a valid name using letters only (e.g. Ahmad bin Ali).`;
        }
      } else if (curField.field_key === 'gender') {
        if (/^(?:1|male|m|lelaki|男)$/i.test(val)) val = 'male';
        else if (/^(?:2|female|f|perempuan|wanita|女)$/i.test(val)) val = 'female';
        else {
          isValid = false;
          err = `Please reply with *1* for Male or *2* for Female.`;
        }
      } else if (curField.field_key === 'birthday') {
        let y, m, d, mt;
        if ((mt = val.match(/^(\d{4})[-\/.](\d{1,2})[-\/.](\d{1,2})$/))) { y = +mt[1]; m = +mt[2]; d = +mt[3]; }
        else if ((mt = val.match(/^(\d{1,2})[-\/.](\d{1,2})[-\/.](\d{4})$/))) { d = +mt[1]; m = +mt[2]; y = +mt[3]; }
        
        if (y && m && d) {
          const dt = new Date(Date.UTC(y, m - 1, d));
          if (dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d && dt.getTime() <= NOW && y >= 1920) {
            val = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
          } else {
            isValid = false;
            err = `Please enter a valid birthday date.`;
          }
        } else {
          isValid = false;
          err = `Please enter your birthday in YYYY-MM-DD or DD/MM/YYYY format (e.g. 1995-05-15).`;
        }
      } else if (curField.field_key === 'state_code' || curField.field_name?.toLowerCase().includes('state')) {
        const cleanState = val.toLowerCase().replace(/[^a-z\s]/g, '').trim();
        let foundCode = null, foundName = null;
        for (const [stKey, stCode] of Object.entries(STATES_MAP)) {
          if (cleanState.includes(stKey) || stKey.includes(cleanState)) {
            foundCode = stCode;
            foundName = stKey.charAt(0).toUpperCase() + stKey.slice(1);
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
        fastOutput = `${err}[MSG_SPLIT]${promptField(curIdx, session.data)}`;
        isFastPath = true;
      } else {
        session.data[curField.field_key] = val;
        session.current_field_index = curIdx + 1;
        fastOutput = promptField(session.current_field_index, session.data);
        isFastPath = true;
      }
    }
  }
}
else {
  // 1. Guest Registration Trigger
  if (/(?:register|sign ?up|join|daftar|become a member|membership|开户|注册)/i.test(lower)) {
    session = { stage: 'collecting', current_field_index: 0, data: {}, ts: NOW };
    sd.guest_reg[phone] = session;
    fastOutput = `Welcome to *${brandName}*! 🎉 Let's get your membership set up in just a few quick steps.[MSG_SPLIT]${promptField(0, session.data)}`;
    isFastPath = true;
  }
  
  // 2. Greetings Fast-Path
  else if (/^(?:(?:hi+|hello+|hey+|hai+|hye+|yo+|hola|salam|morning|good morning|afternoon|good afternoon|evening|good evening)(?: there)?|你好|哈罗)$/i.test(lower)) {
    const greeting = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = `${greeting}! 🌟 Welcome to *${brandName}*.[MSG_SPLIT]Feel free to ask about our store locations or ongoing deals! Reply *Sign up* anytime to register in less than a minute. ✨`;
    isFastPath = true;
  }

  // 3. Location reply or Outlets routing
  else if (/(?:outlet|location|store|branch|where|address|lokasi|cawangan|分店|地址|nearest|terdekat)/i.test(lower) ||
           /(?:puchong|subang|selangor|perak|penang|johor|kl|kuala lumpur)/i.test(lower)) {
    const outlets = checkMember.outlets || [];
    
    // Check if user specifically requested an area or replied with area
    const match = outlets.find(o => {
      const c = String(o.city || '').toLowerCase();
      const a = String(o.address || '').toLowerCase();
      return (c && lower.includes(c)) || (a && lower.includes(a));
    });

    if (match) {
      fastOutput = `Our *${match.outlet_name}* outlet is located in ${match.city}! 📍\n🏠 ${match.address}\n📞 ${match.contact_number || '-'}[MSG_SPLIT]Reply *Sign up* anytime to get your member pass and earn points on your visit! ✨`;
    } else if (lower.includes('puchong')) {
      fastOutput = `Our *PFCC* outlet is located right in Puchong! 📍\n🏠 Puchong, 57000 Selangor\n📞 0173456789[MSG_SPLIT]Reply *Sign up* anytime to get your member pass and earn points on your visit! ✨`;
    } else if (outlets.length > 0) {
      const list = outlets.slice(0, 3).map((o, idx) => `📍 *${o.outlet_name || 'Store #' + (idx+1)}* (${o.city || 'Malaysia'})\n🏠 ${o.address || ''}\n📞 ${o.contact_number || '-'}`).join('\n\n');
      fastOutput = `Here are our store locations! 🏪\n\n${list}[MSG_SPLIT]Tell me your current area or city, and I'll find the nearest branch for you! 📍`;
    } else {
      fastOutput = `Here is our store directory! 🏪[MSG_SPLIT]Tell me your current area or city, and I'll find the nearest branch for you! 📍`;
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
    fastOutput = `${mediaPrefix}Here are our latest ongoing campaigns! 🎯\n\n${dealsText}[MSG_SPLIT]Reply *Sign up* anytime to join our club and start earning points! 😊`;
    isFastPath = true;
  }

  // 5. Distinct Monthly Promotion Routing (Zero hardcoding, with promo image)
  else if (/(?:promo|deal|discount|offer|promotion|voucher|baucar|diskaun|promosi|促销)/i.test(lower)) {
    const promoItems = [];
    let promoImg = null;
    promotionsList.forEach(p => {
      promoItems.push(`🎁 *${p.title}*${p.description && p.description !== '-' ? ` — ${p.description}` : ''}`);
      if (!promoImg && p.image_url) promoImg = p.image_url;
    });
    const dealsText = promoItems.length > 0 ? promoItems.join('\n') : `Check back soon for upcoming monthly promotions!`;
    const mediaPrefix = promoImg ? `[MEDIA_IMAGE: ${promoImg}]\n` : '';
    fastOutput = `${mediaPrefix}Here are our latest monthly promotions! 🎁\n\n${dealsText}[MSG_SPLIT]Reply *Sign up* anytime to claim your welcome rewards! 😊`;
    isFastPath = true;
  }
}

return {
  is_fast_path: isFastPath,
  isFastPath,
  is_registration_submit: isRegistrationSubmit,
  reg_payload: regPayload,
  output: fastOutput,
  text: fastOutput,
  phone,
  brand_name: brandName,
  userText
};
