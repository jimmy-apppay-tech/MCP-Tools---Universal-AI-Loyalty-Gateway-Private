// Instant Intent Classifier v9: short-message fast paths + confirmed profile updates
// 100% Dynamic: Zero hardcoding, No links, Rich CRM promo images, Distinct promo vs campaign outputs

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const userText = String(ext.userText || '').trim();
const phone = ext.senderPhone;
const timeOfDay = ext.timeOfDay || 'day';
const memberData = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const brandName = memberData.brand_name || 'our store';
const NOW = Date.now();
const TTL = 120000; // pending questions / confirmations expire after 2 minutes

// ---- short-lived per-member state ----
const sd = $getWorkflowStaticData('global');
sd.sessions ??= {};
for (const [k, s] of Object.entries(sd.sessions)) if (NOW - (s.ts || 0) > 600000) delete sd.sessions[k];
let session = sd.sessions[phone] || {};
if (session.ts && NOW - session.ts > TTL) { delete sd.sessions[phone]; session = {}; }

// ---- Malaysian states (ISO 3166-2:MY) ----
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
const showState = s => CODE_TO_NAME[String(s || '').toUpperCase()] || s || 'None';
const usesCodes = /^MY-\d{2}$/i.test(String(memberData.state || ''));

// ---- member data ----
const memberName = memberData.member_name || 'Member';
const points = memberData.point_balance ?? 0;
const cashRebate = memberData.cash_rebate_value || 'RM 0.00';
const vouchersCount = memberData.vouchers_count ?? 0;
const birthday = memberData.birthday || 'None';
const stateDisp = showState(memberData.state);
const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const campaignsList = memberData.campaigns || [];
const promotionsList = memberData.promotions || [];

// ---- text normalisation ----
const norm = userText.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim();
const words = norm ? norm.split(' ').length : 0;
const padded = ` ${norm} `;
const hasWord = (...kw) => kw.some(k => /[一-鿿]/.test(k) ? norm.includes(k) : padded.includes(` ${k} `));
const short = words <= 6 && userText.length <= 60;
const BLOCK = ['pay', 'how', 'why', 'redeem', 'earn', 'apply', 'lost', 'replace', 'expire', 'expiry', 'use', 'terms', 'tnc', 'buy', 'not', 'cannot', 'problem', 'error'];
const ok = short && !hasWord(...BLOCK);

const isStamp = ok && hasWord('stamp', 'stamps', 'cop', 'setem', '印章', '集点卡');
const isQR = ok && !isStamp && hasWord('qr', 'pass', 'card', 'barcode', 'scan', 'kad', '二维码', '会员卡');
const isVoucher = ok && !isStamp && !isQR && hasWord('voucher', 'vouchers', 'kupon', 'baucar', 'coupon', 'coupons', '优惠券', '卡券');
const isBalance = ok && !isStamp && !isQR && !isVoucher && hasWord('point', 'points', 'balance', 'rebate', 'baki', 'mata', '积分', '余额');
const isOutlet = ok && hasWord('outlet', 'outlets', 'store', 'stores', 'branch', 'branches', 'location', 'locations', 'cawangan', 'kedai', '分店', '分行', '地址');

// Distinct Campaign vs Promotion triggers
const isCampaign = ok && !isVoucher && hasWord('campaign', 'campaigns', 'kempen', '活动');
const isPromo = ok && !isCampaign && !isVoucher && hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'diskaun', '促销');

const isGreeting = /^(?:(?:hi+|hello+|hey+|hai+|hye+|yo+|hola|salam|morning|good morning|afternoon|good afternoon|evening|good evening)(?: there)?|你好|哈罗)$/.test(norm);
const isProfileView = /^(?:(?:show|view|check|see|tunjuk|edit|update)\s+)?(?:me\s+)?(?:my\s+)?(?:profile|profil|maklumat)$/.test(norm);
const askName = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:name|nama)$/.test(norm);
const askState = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:state|negeri)$/.test(norm);
const askBday = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:birthday|bday|tarikh\s+lahir)$/.test(norm);

const YES = /^(?:yes|y|ya|yep|yup|confirm|betul|ok|okay|submit|activate|是|好|确认)$/i;
const NO = /^(?:no|n|nope|wrong|salah|cancel|batal|tak|taknak|不|不要|取消)$/i;
const STOP = /^(?:stop|quit|exit|cancel|batal|nevermind|never mind|nvm)$/i;

// Profile display card helper
const profileCard = () => `👤 *Current Profile:*
• Full Name: ${memberName}
• Mobile: ${phone}
• Birthday: ${birthday}
• State / Region: ${stateDisp}`;

// Extraction helpers
const extractNewName = t => {
  const m = t.match(/^(?:(?:change|update|tukar|set)\s+(?:my\s+)?name\s+to\s+)(.+)$/i);
  return m ? m[1].trim() : null;
};
const extractNewState = t => {
  const m = t.match(/^(?:(?:change|update|tukar|set)\s+(?:my\s+)?state\s+to\s+)(.+)$/i);
  return m ? m[1].trim() : null;
};
const extractNewBirthday = t => {
  const m = t.match(/^(?:(?:change|update|tukar|set)\s+(?:my\s+)?(?:birthday|bday)\s+to\s+)(.+)$/i);
  return m ? m[1].trim() : null;
};

const parseState = s => {
  const raw = String(s || '').trim().toLowerCase();
  for (const [k, code] of Object.entries(STATES)) {
    if (raw === k || raw.includes(k)) return { code, name: CODE_TO_NAME[code] };
  }
  return null;
};

const parseBirthday = s => {
  const raw = String(s || '').trim();
  const m1 = raw.match(/^(\d{4})[-\/\.](\d{1,2})[-\/\.](\d{1,2})$/);
  if (m1) {
    const y = parseInt(m1[1]), mo = parseInt(m1[2]), d = parseInt(m1[3]);
    if (mo >= 1 && mo <= 12 && d >= 1 && d <= 31 && y >= 1900 && y <= new Date().getFullYear()) {
      return `${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    }
  }
  const m2 = raw.match(/^(\d{1,2})[-\/\.](\d{1,2})[-\/\.](\d{4})$/);
  if (m2) {
    const d = parseInt(m2[1]), mo = parseInt(m2[2]), y = parseInt(m2[3]);
    if (mo >= 1 && mo <= 12 && d >= 1 && d <= 31 && y >= 1900 && y <= new Date().getFullYear()) {
      return `${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    }
  }
  return null;
};

let isFastPath = false;
let isProfileUpdate = false;
let updatedField = null;
let newFullname = null;
let newState = null;
let newStateDisplay = null;
let newBirthday = null;
let fastOutput = null;

const directName = extractNewName(userText);
const directState = extractNewState(userText);
const directBday = extractNewBirthday(userText);

const anyIntent = isStamp || isQR || isVoucher || isBalance || isOutlet || isCampaign || isPromo || isGreeting || isProfileView || askName || askState || askBday;

if (session.stage === 'confirm') {
  if (YES.test(norm)) {
    isProfileUpdate = true;
    updatedField = session.field_label;
    newFullname = session.payload?.fullname || null;
    newState = session.payload?.state || null;
    newStateDisplay = session.payload?.stateDisplay || null;
    newBirthday = session.payload?.birthday || null;
    delete sd.sessions[phone];
  } else if (NO.test(norm) || STOP.test(norm)) {
    delete sd.sessions[phone];
    fastOutput = `No problem, ${memberName}! Kept your ${session.field_label || 'profile'} as it was. Anything else I can help with? 😊`;
    isFastPath = true;
  } else if (anyIntent) {
    delete sd.sessions[phone];
  } else {
    fastOutput = `Would you like me to update your ${session.field_label} to *${session.display_value}*?\n\nReply *YES* to confirm or *NO* to cancel.`;
    isFastPath = true;
  }
}

if (!isProfileUpdate && !isFastPath) {
  let cand = null;
  if (directName) cand = { field: 'fullname', raw: directName };
  else if (directState) cand = { field: 'state', raw: directState };
  else if (directBday) cand = { field: 'birthday', raw: directBday };
  else if (session.pending_field && !anyIntent && !STOP.test(norm) && userText.length >= 2 && userText.length <= 60) {
    cand = { field: session.pending_field, raw: userText };
  }

  if (cand) {
    const confirmPrompt = (label, displayVal, payload) => {
      sd.sessions[phone] = {
        stage: 'confirm',
        field_label: label,
        display_value: displayVal,
        payload,
        ts: NOW
      };
      fastOutput = `Just to confirm, you want to change your *${label}* to *${displayVal}*?\n\nReply *YES* to confirm or *NO* to cancel.`;
      isFastPath = true;
    };
    const retry = () => { sd.sessions[phone] = { pending_field: cand.field, ts: NOW }; isFastPath = true; };

    if (cand.field === 'fullname') {
      const clean = cand.raw.replace(/['"]/g, '').trim();
      if (clean.length >= 2 && !/\d{3,}/.test(clean)) confirmPrompt('Full Name', clean, { fullname: clean });
      else { fastOutput = `Please send a valid name like *Change name to Jimmy Palmer*.`; retry(); }
    } else if (cand.field === 'state') {
      const s = parseState(cand.raw);
      if (s) confirmPrompt('State / Region', s.name, { state: usesCodes ? s.code : s.name, stateDisplay: s.name });
      else { fastOutput = `I couldn't match that to a state. Please use one of: Johor, Kedah, Kelantan, Melaka, Negeri Sembilan, Pahang, Pulau Pinang, Perak, Perlis, Selangor, Terengganu, Sabah, Sarawak, Kuala Lumpur, Labuan, Putrajaya.`; retry(); }
    } else {
      const b = parseBirthday(cand.raw);
      if (b) confirmPrompt('Birthday', b, { birthday: b });
      else { fastOutput = `Please send a valid birthday like *Change birthday to 1998-05-12* (YYYY-MM-DD or DD/MM/YYYY).`; retry(); }
    }
  } else {
    if (session.pending_field && (anyIntent || STOP.test(norm))) delete sd.sessions[phone];

    if (isStamp) {
      fastOutput = `[MEDIA_IMAGE: ${gatewayBaseUrl}/api/v2/stamp_card/${phone}_${NOW}.png]\nHere is your live Stamp Card, ${memberName}! 🎁 Collect stamps with every purchase to unlock exclusive brand gifts!`;
      isFastPath = true;
    } else if (isQR) {
      fastOutput = `[MEDIA_IMAGE: ${gatewayBaseUrl}/api/v2/member_qr/${phone}_${NOW}.png]\n👤 *${memberName}*\n• Mobile: ${phone}\n• Birthday: ${birthday}\n• State: ${stateDisp}`;
      isFastPath = true;
    } else if (isVoucher && vouchersCount === 0) {
      fastOutput = `You currently have 0 active vouchers, ${memberName}. Earn more points with every visit to unlock exclusive rewards! ✨`;
      isFastPath = true;
    } else if (isBalance) {
      fastOutput = `Hey ${memberName}! ✨\n\n• *Live Points:* ${points} pts (worth *${cashRebate}* instant rebate)\n• *Active Vouchers:* ${vouchersCount}\n\nWould you like me to pull up your QR code pass to scan at the counter?`;
      isFastPath = true;
    } else if (askName) {
      sd.sessions[phone] = { pending_field: 'name', ts: NOW };
      fastOutput = `Sure thing, ${memberName}! 😊\n\n${profileCard()}\n\nWhat would you like your name changed to?`;
      isFastPath = true;
    } else if (askState) {
      sd.sessions[phone] = { pending_field: 'state', ts: NOW };
      fastOutput = `Sure, ${memberName}! Which state or region should I update your profile to? (e.g. Perak, Selangor, Johor, Penang) 📍`;
      isFastPath = true;
    } else if (askBday) {
      sd.sessions[phone] = { pending_field: 'birthday', ts: NOW };
      fastOutput = `Sure, ${memberName}! What is your birthday? (YYYY-MM-DD or DD/MM/YYYY) 🎂`;
      isFastPath = true;
    } else if (isGreeting) {
      const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
      fastOutput = `${g} ${memberName}! ✨\n\nWelcome back to ${brandName}. You have *${points} points* (worth *${cashRebate}*) and *${vouchersCount} active voucher(s)* ready.\n\nHow can I help you today? Reply *"QR"* for your digital pass, *"Stamps"* for your stamp card, or ask about our store locations!`;
      isFastPath = true;
    } else if (isOutlet) {
      const outlets = memberData.outlets || [];
      const userState = stateDisp && stateDisp !== 'None' ? stateDisp : null;
      const stateQuestion = userState 
        ? `Are you currently in *${userState}*? Or tell me your current area or city, so I can find the nearest branch for you! 📍`
        : `Tell me your current area or city, and I'll find the nearest branch for you! 📍`;

      if (outlets.length > 0) {
        const list = outlets.map((o, idx) => `📍 *${o.outlet_name || 'Store #' + (idx+1)}*\n🏠 ${o.address || ''}\n⏰ ${o.operating_hours || '10:00 AM - 10:00 PM'}\n📞 ${o.contact_number || ''}`).join('\n\n');
        fastOutput = `Here are our store locations, ${memberName}! 🏪\n\n${list}\n\n${stateQuestion}`;
      } else {
        fastOutput = `Here is our store directory, ${memberName}! 🏪\n\n${stateQuestion}`;
      }
      isFastPath = true;
    } else if (isCampaign) {
      // Distinct Campaign inquiry
      const campItems = [];
      let promoImg = null;
      campaignsList.forEach(c => {
        campItems.push(`🎯 *${c.title}*`);
        if (!promoImg && c.image_url) promoImg = c.image_url;
      });
      const dealsText = campItems.length > 0 ? campItems.join('\n') : `Check back soon for new exciting member campaigns!`;
      const mediaPrefix = promoImg ? `[MEDIA_IMAGE: ${promoImg}]\n` : '';
      fastOutput = `${mediaPrefix}Here are our latest ongoing campaigns, ${memberName}! 🎯\n\n${dealsText}\n\nWould you like more details on any of these campaigns? 😊`;
      isFastPath = true;
    } else if (isPromo) {
      // Distinct Monthly Promotion inquiry
      const promoItems = [];
      let promoImg = null;
      promotionsList.forEach(p => {
        promoItems.push(`🎁 *${p.title}*${p.subtitle ? ` — ${p.subtitle}` : ''}`);
        if (!promoImg && p.image_url) promoImg = p.image_url;
      });
      const dealsText = promoItems.length > 0 ? promoItems.join('\n') : `Check back soon for upcoming monthly promotions!`;
      const mediaPrefix = promoImg ? `[MEDIA_IMAGE: ${promoImg}]\n` : '';
      fastOutput = `${mediaPrefix}Here are our latest monthly promotions, ${memberName}! 🎁\n\n${dealsText}\n\nFeel free to ask if you'd like more details on any deal! 😊`;
      isFastPath = true;
    } else if (isProfileView) {
      fastOutput = `Sure, ${memberName}! Here's your current profile:\n\n${profileCard()}\n\nWould you like to update any of these? Just reply with:\n• *Change name to [New Name]*\n• *Change state to [State]*\n• *Change birthday to [YYYY-MM-DD]*\n\nI'll ask you to confirm before saving. ✍️`;
      isFastPath = true;
    }
  }
}

return {
  is_fast_path: isFastPath,
  isFastPath: isFastPath,
  is_profile_update: isProfileUpdate,
  updated_field: updatedField,
  new_fullname: newFullname,
  new_state: newState,
  new_state_display: newStateDisplay,
  new_birthday: newBirthday,
  output: fastOutput,
  fastOutput: fastOutput,
  userText,
  phone,
  member_name: memberName,
  point_balance: points,
  cash_rebate_value: cashRebate,
  vouchers_count: vouchersCount,
  birthday,
  state: stateDisp
};
