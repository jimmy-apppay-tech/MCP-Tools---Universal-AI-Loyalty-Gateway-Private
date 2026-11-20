// ============================================================================
// Unified Loyalty & Guest Intent Classifier (FastPath + Deterministic Form Engine)
// Production Hardened v7: Real Date Check, Filler Words Allowed, Strict FastPath
// ============================================================================

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const userText = String(ext.userText || '').trim();
const phone = String(ext.senderPhone || '').replace(/\D/g, '');
const timeOfDay = ext.timeOfDay || 'day';
const checkCRM = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const NOW = Date.now();
const TTL = 600000; // 5 minutes TTL for active registration sessions

// Member Status Detection
const isMember = (checkCRM.status === 'already_registered');
const isGuest = !isMember;

// Brand & Customer Identity
const brandName = checkCRM.brand_name || checkCRM.brand_config?.brand_name || 'our brand';
const memberName = checkCRM.member_name || (isMember ? 'there' : '');
const memberId = checkCRM.member_id || phone;

// CRM Dynamic Data
let crmOutlets = Array.isArray(checkCRM.outlets) ? checkCRM.outlets : [];
const crmPromos = Array.isArray(checkCRM.promotions) ? checkCRM.promotions : [];
const crmCampaigns = Array.isArray(checkCRM.campaigns) ? checkCRM.campaigns : [];

const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';

// Member Financials
const points = checkCRM.point_balance ?? 0;
const cashRebate = checkCRM.cash_rebate_value || 'RM 0.00';
const vouchersCount = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers.length : (checkCRM.active_vouchers ?? 0);

// Malaysian States Normalization & Validation
const VALID_STATES = {
  'johor': 'Johor', 'kedah': 'Kedah', 'kelantan': 'Kelantan', 'melaka': 'Melaka', 'malacca': 'Melaka',
  'negeri sembilan': 'Negeri Sembilan', 'n9': 'Negeri Sembilan', 'pahang': 'Pahang',
  'pulau pinang': 'Pulau Pinang', 'penang': 'Pulau Pinang', 'perak': 'Perak', 'perlis': 'Perlis',
  'selangor': 'Selangor', 'terengganu': 'Terengganu', 'sabah': 'Sabah', 'sarawak': 'Sarawak',
  'kuala lumpur': 'Kuala Lumpur', 'kl': 'Kuala Lumpur', 'labuan': 'Labuan', 'putrajaya': 'Putrajaya'
};

const resolveState = (input) => {
  if (!input) return null;
  const clean = input.toLowerCase().replace(/[^a-z0-9\s]/g, '').trim();
  return VALID_STATES[clean] || null;
};

// Strict Real Calendar Date Validator (prevents 31/02/2000, 31/04/2000, etc.)
const parseAndValidateBirthday = (input) => {
  if (!input) return null;
  const str = input.trim().replace(/[./]/g, '-');
  const dmyMatch = str.match(/^(\d{1,2})-(\d{1,2})-(\d{4})$/);
  const ymdMatch = str.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  
  let d, m, y;
  if (dmyMatch) {
    d = parseInt(dmyMatch[1], 10);
    m = parseInt(dmyMatch[2], 10);
    y = parseInt(dmyMatch[3], 10);
  } else if (ymdMatch) {
    y = parseInt(ymdMatch[1], 10);
    m = parseInt(ymdMatch[2], 10);
    d = parseInt(ymdMatch[3], 10);
  } else {
    return null;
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
};

// Dynamic State Storage via Static Data
const sd = $getWorkflowStaticData('global');
sd.sessions ??= {};

let session = sd.sessions[phone] || {};
if (session.ts && (NOW - session.ts > TTL)) {
  delete sd.sessions[phone];
  session = {};
}

// Clean and strip polite conversational filler words so fast-path triggers smoothly
// e.g., "my points please", "can send qr?", "check balance"
const rawNorm = userText.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').trim();
const FILLERS = new Set(['please', 'pls', 'tolong', 'nak', 'mau', 'can', 'boleh', 'give', 'bagi', 'send', 'hantar', 'show', 'tunjuk', 'my', 'saya', 'punya', 'me', 'the', 'check', 'semak']);
const cleanTokens = rawNorm.split(/\s+/).filter(w => !FILLERS.has(w) && Boolean(w));
const norm = cleanTokens.join(' ');
const words = cleanTokens.length;

const hasWord = (...kw) => kw.some(k => norm === k || norm.startsWith(k + ' ') || norm.endsWith(' ' + k) || norm.includes(' ' + k + ' '));

// Complex Question Guard: "how to redeem", "can I pay with card", "why my points" go to Agent
const isComplexQuestion = /^(?:how|why|what|boleh ke|macam mana|cara|adakah|apakah)\b/i.test(rawNorm) ||
  rawNorm.includes('redeem') || rawNorm.includes('tebus') || rawNorm.includes('tukar') ||
  rawNorm.includes('pay') || rawNorm.includes('bayar');

const ok = words <= 4 && !isComplexQuestion;

// Intent detection
const isGreeting = (words <= 2) && (
  /^(?:hi|hey|hello|halo|hai|selamat\s+(?:pagi|petang|malam)|good\s+(?:morning|afternoon|evening)|assalam|salam)$/i.test(rawNorm)
);

const isOutlet = hasWord(
  'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
  'store', 'stores', 'branch', 'branches', 'location', 'locations',
  'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
);
const isAllListRequest = hasWord('all', 'whole', 'full', 'list', 'semua', 'semuanya', 'full list', 'whole list');
const isCampaign = ok && hasWord('campaign', 'campaigns', 'kempen', '活动');
const isPromo = ok && !isCampaign && hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'tawaran', '优惠', '促销');

// Member-Specific Intents
const isStamp = ok && hasWord('stamp', 'stamps', 'cop', 'setem', '印章', '集点卡');
const isQR = ok && !isStamp && (
  norm === 'qr' || norm === 'qr code' || norm === 'pass' || norm === 'card' || norm === 'kad' || norm === 'where card' || norm === 'where is my card' ||
  norm === 'barcode' || norm === 'kad ahli' || norm === '二维码' || norm === '会员卡'
);
const isVoucher = ok && !isStamp && !isQR && (
  norm === 'voucher' || norm === 'vouchers' || norm === 'kupon' || norm === 'baucar' || norm === 'coupon' || norm === 'coupons'
);
const isBalance = ok && !isStamp && !isQR && !isVoucher && (
  norm === 'points' || norm === 'point' || norm === 'balance' || norm === 'baki' || norm === 'what balance' || norm === 'what is my balance' || norm === 'mata' || norm === 'baki mata'
);
const isProfileView = (norm === 'profile' || norm === 'profil' || norm === 'maklumat');

// Guest-Specific Intents
const isSignup = hasWord('sign up', 'signup', 'register', 'join', 'daftar', 'membership');

// Any intent flag
const anyIntent = (isGreeting || isBalance || isVoucher || isQR || isPromo || isCampaign || isStamp || isProfileView || isSignup || isOutlet);

// Control keywords
const CONFIRM = /^(?:yes|y|confirm|ok|okay|betul|ya|setuju|proceed|sure|yep|yeah|boleh)$/i;
const CANCEL = /^(?:cancel|batal|stop|quit|exit|tak nak|keluar)$/i;

let fastOutput = null;
let isFastPath = false;
let mediaUrl = null;
let hasMedia = false;
let isRegistrationSubmission = false;
let registrationData = null;

// ============================================================================
// CONCISE OUTLET HELPERS
// ============================================================================

const formatGroupedFullOutletList = () => {
  if (crmOutlets.length === 0) return `No active branches found at the moment. 😊`;

  const tree = {};
  for (const o of crmOutlets) {
    const st = o.state || 'Other Regions';
    const ct = o.city || 'General Area';
    tree[st] ??= {};
    tree[st][ct] ??= [];
    tree[st][ct].push(o);
  }

  let text = `Here is our complete store directory! 📍\n\n`;
  for (const [stateName, cities] of Object.entries(tree)) {
    text += `*${stateName}*\n`;
    for (const [cityName, outlets] of Object.entries(cities)) {
      text += `  • *${cityName}*\n`;
      for (const o of outlets) {
        text += `    - ${o.outlet_name}\n`;
      }
    }
    text += `\n`;
  }
  return text.trim();
};

const LOCATION_STOP_WORDS = new Set([
  'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
  'store', 'stores', 'branch', 'branches', 'nearby', 'location', 'locations',
  'any', 'got', 'where', 'find', 'show', 'the', 'in', 'at', 'near', 'me', 'list',
  'please', 'tell', 'which', 'how', 'want', 'to', 'know', 'see', 'view', 'cawangan', 'kedai', 'terdekat'
]);

const findMatchingOutlets = (queryText) => {
  const clean = queryText.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ');
  const tokens = clean.split(/\s+/).filter(w => !LOCATION_STOP_WORDS.has(w) && w.length >= 3);
  if (tokens.length === 0) return [];

  return crmOutlets.filter(o => {
    const c = String(o.city || '').toLowerCase();
    const s = String(o.state || '').toLowerCase();
    const n = String(o.outlet_name || '').toLowerCase();
    const a = String(o.address || '').toLowerCase();

    return tokens.some(t => {
      if (c && (c.includes(t) || t.includes(c))) return true;
      if (s && (s.includes(t) || t.includes(s))) return true;
      if (n && (n.includes(t) || t.includes(n))) return true;
      const addrWords = a.replace(/[^\p{L}\p{N}\s]/gu, ' ').split(/\s+/);
      if (addrWords.some(aw => aw === t && !LOCATION_STOP_WORDS.has(aw))) return true;
      return false;
    });
  });
};


// ============================================================================
// DYNAMIC REGISTRATION SCHEMA ENGINE (UNIVERSAL PLUG-AND-PLAY)
// ============================================================================

const DEFAULT_REG_FIELDS = [
  { field_key: 'fullname', field_name: 'Full Name', type: 'text', is_required: true },
  { field_key: 'contact', field_name: 'Phone Number', type: 'text', is_required: true },
  { field_key: 'gender', field_name: 'Gender', type: 'select', is_required: true },
  { field_key: 'birthday', field_name: 'Birthday', type: 'date', is_required: true },
  { field_key: 'state_code', field_name: 'State', type: 'select', is_required: true },
  { field_key: 'referral_by', field_name: 'Referral code', type: 'text', is_required: false },
  { field_key: 'password', field_name: 'Password', type: 'password', is_required: true },
  { field_key: 'password_confirm', field_name: 'Confirm Password', type: 'password', is_required: true }
];

const activeRegSchema = (Array.isArray(checkCRM.registration_fields) && checkCRM.registration_fields.length > 0)
  ? checkCRM.registration_fields
  : DEFAULT_REG_FIELDS;

function getFieldPrompt(field, currentPhone, currentReg) {
  const name = field.field_name || field.field_key;
  const key = field.field_key;
  const isReq = field.is_required !== false;
  const reqSuffix = isReq ? '' : ' (Reply with code, or reply *No* to skip)';

  if (key === 'fullname' || key === 'name') {
    return `What's your full name? (letters only)${reqSuffix}`;
  }
  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    const greetingName = currentReg?.fullname ? `Thanks, ${currentReg.fullname}! 😊\n\n` : '';
    return `${greetingName}We detected your phone as \`${currentPhone}\`. Is this the number you want to use? (Reply *YES* to confirm, or enter your preferred number)`;
  }
  if (key === 'gender') {
    return `What is your gender? (Please reply *Male* or *Female*)${reqSuffix}`;
  }
  if (key === 'birthday' || field.type === 'date') {
    return `When is your birthday? (Please reply in *DD/MM/YYYY* format, e.g. 20/02/2000)${reqSuffix}`;
  }
  if (key === 'state' || key === 'state_code') {
    return `Which Malaysian state do you reside in? (e.g. Selangor, KL, Johor, Penang)${reqSuffix}`;
  }
  if (key === 'referral_by' || key === 'referral_code') {
    return `Do you have a referral code or invite code? (Reply with code, or reply *No* to skip)`;
  }
  if (key === 'password' || key === 'pin') {
    return `Please enter a password for your account (minimum 6 characters). 🔒`;
  }
  if (key === 'password_confirm' || key === 'confirm_password') {
    return `Please re-enter your password to confirm. 🔒`;
  }
  if (key === 'email' || field.type === 'email') {
    return `What is your email address?${reqSuffix}`;
  }
  return `Please provide your *${name}*${reqSuffix}:`;
}

function validateAndFormatInput(field, input, regData, currentPhone) {
  const key = field.field_key;
  const trimmed = input.trim();
  const isReq = field.is_required !== false;

  if (!isReq && (trimmed.toLowerCase() === 'no' || trimmed.toLowerCase() === 'none' || trimmed.toLowerCase() === 'skip' || trimmed.toLowerCase() === 'tiada' || CANCEL.test(trimmed))) {
    return { ok: true, val: '' };
  }

  if (key === 'fullname' || key === 'name') {
    if (trimmed.length < 2 || /^\d+$/.test(trimmed)) {
      return { ok: false, err: `Please provide a valid full name (letters only). 😊\n\nWhat's your full name?` };
    }
    return { ok: true, val: trimmed };
  }

  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    if (CONFIRM.test(trimmed)) {
      return { ok: true, val: currentPhone };
    }
    const cleanPhone = trimmed.replace(/\D/g, '');
    if (cleanPhone.length >= 8 && cleanPhone.length <= 15) {
      return { ok: true, val: cleanPhone };
    }
    return { ok: false, err: `Please enter a valid mobile number (e.g. 0123456789) or reply *YES* to use \`${currentPhone}\`.` };
  }

  if (key === 'gender') {
    const g = trimmed.toLowerCase();
    if (['female', 'f', 'perempuan', 'wanita', '女'].includes(g)) return { ok: true, val: 'Female' };
    if (['male', 'm', 'lelaki', '男'].includes(g)) return { ok: true, val: 'Male' };
    return { ok: false, err: `Please reply with *Male* or *Female* for gender. 😊` };
  }

  if (key === 'birthday' || field.type === 'date') {
    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }

  if (key === 'state' || key === 'state_code') {
    const resolved = resolveState(trimmed);
    if (resolved) return { ok: true, val: resolved };
    return { ok: false, err: `Please enter a valid Malaysian state (e.g. Selangor, KL, Johor, Penang, Perak, Sabah, Sarawak). 😊` };
  }

  if (key === 'referral_by' || key === 'referral_code') {
    return { ok: true, val: trimmed };
  }

  if (key === 'password' || key === 'pin') {
    if (trimmed.length < 6) {
      return { ok: false, err: `Password must be at least 6 characters. Please enter a password: 🔒` };
    }
    return { ok: true, val: trimmed };
  }

  if (key === 'password_confirm' || key === 'confirm_password') {
    if (trimmed !== regData.password) {
      return { ok: false, err: `Passwords do not match! ⚠️\n\nPlease re-enter your password:` };
    }
    return { ok: true, val: trimmed };
  }

  if (key === 'email' || field.type === 'email') {
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      return { ok: false, err: `Please enter a valid email address (e.g. name@example.com).` };
    }
    return { ok: true, val: trimmed };
  }

  if (isReq && trimmed.length === 0) {
    return { ok: false, err: `This field is required. Please provide your ${field.field_name || key}:` };
  }

  return { ok: true, val: trimmed };
}

// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)
if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {
  if (CANCEL.test(userText.trim())) {
    delete sd.sessions[phone];
    fastOutput = `Registration cancelled. Let me know whenever you'd like to sign up! 😊`;
    isFastPath = true;
  } else {
    session.ts = NOW;
    const reg = session.reg_data ??= {};
    
    // Support legacy reg_step fallback or dynamic index
    let currIdx = (session.reg_field_idx !== undefined) 
      ? Number(session.reg_field_idx) 
      : activeRegSchema.findIndex(f => f.field_key === session.reg_step || f.field_key === 'fullname');
    if (currIdx < 0) currIdx = 0;

    const currField = activeRegSchema[currIdx];

    if (currField) {
      const valRes = validateAndFormatInput(currField, userText, reg, phone);
      if (!valRes.ok) {
        fastOutput = valRes.err;
        isFastPath = true;
      } else {
        reg[currField.field_key] = valRes.val;
        const nextIdx = currIdx + 1;

        if (nextIdx < activeRegSchema.length) {
          session.reg_field_idx = nextIdx;
          session.reg_step = activeRegSchema[nextIdx].field_key;
          const nextField = activeRegSchema[nextIdx];
          fastOutput = getFieldPrompt(nextField, phone, reg);
          isFastPath = true;
        } else {
          // All schema fields completed! Submit to CRM
          isRegistrationSubmission = true;
          const STATE_TO_CODE = {
            'Johor': 'JHR', 'Kedah': 'KDH', 'Kelantan': 'KTN', 'Melaka': 'MLK',
            'Negeri Sembilan': 'NSN', 'Pahang': 'PHG', 'Pulau Pinang': 'PNG', 'Perak': 'PRK',
            'Perlis': 'PLS', 'Selangor': 'SGR', 'Terengganu': 'TRG', 'Sabah': 'SBH',
            'Sarawak': 'SWK', 'Kuala Lumpur': 'KL', 'Labuan': 'LBN', 'Putrajaya': 'PJY'
          };
          
          const rawState = reg.state_code || reg.state || '';
          const stateCode = STATE_TO_CODE[rawState] || rawState || 'KL';

          registrationData = {
            action: 'register',
            ...reg,
            contact: reg.contact || phone,
            state: rawState,
            state_code: stateCode
          };
          delete sd.sessions[phone];
          fastOutput = `Submitting your registration... ⏳`;
          isFastPath = true;
        }
      }
    }
  }

  if (!isRegistrationSubmission && sd.sessions[phone]) {
    sd.sessions[phone] = session;
  }
}

// ============================================================================
// CONVERSATION BRANCHING (NORMAL CHAT & TRIGGERING SIGNUP)
// ============================================================================

else if ((session.pending_outlet_query || isAllListRequest) && (isAllListRequest || hasWord('whole', 'all', 'full', 'list', 'yes'))) {
  delete sd.sessions[phone];
  fastOutput = formatGroupedFullOutletList();
  isFastPath = true;
} else if (session.pending_outlet_query && words <= 5 && !anyIntent && !CANCEL.test(rawNorm)) {
  delete sd.sessions[phone];
  const matches = findMatchingOutlets(userText);
  if (matches.length > 0) {
    const list = matches.map(o => `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\n🏠 ${o.address || ''}`).join('\n\n');
    fastOutput = `Here are the matching branches near *${userText.trim()}*! 📍\n\n${list}`;
  } else {
    const states = [...new Set(crmOutlets.map(o => o.state).filter(Boolean))];
    fastOutput = `We don't have a branch in *${userText.trim()}* right now! 😊\n\nOur branches are in: *${states.join(', ')}*.\nReply with a city/state, or reply *full list* to see all.`;
    sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
  }
  isFastPath = true;
} else {
  if (session.pending_outlet_query && anyIntent) delete sd.sessions[phone];

  // GREETINGS
  if (isGreeting) {
    const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = isMember
      ? `${g}, ${memberName}! ✨ How can I help you today?`
      : `${g}! ✨ Welcome to ${brandName}. How can I help you today?`;
    isFastPath = true;
  }

  // SIGNUP INTENT (Start deterministic 8-step engine)
  else if (isSignup && isGuest) {
    const firstField = activeRegSchema[0] || { field_key: 'fullname', field_name: 'Full Name' };
    session = { reg_field_idx: 0, reg_step: firstField.field_key, reg_data: {}, ts: NOW };
    sd.sessions[phone] = session;
    fastOutput = `Great, let's get you signed up! 🎉\n\nWhat's your full name? (Reply *cancel* anytime to abort)`;
    isFastPath = true;
  }

  // OUTLETS
  else if (isOutlet) {
    if (isAllListRequest) {
      fastOutput = formatGroupedFullOutletList();
      isFastPath = true;
    } else {
      const directMatches = findMatchingOutlets(userText);
      if (directMatches.length > 0) {
        const list = directMatches.map(o => `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\n🏠 ${o.address || ''}`).join('\n\n');
        fastOutput = `Here are the matching branches! 📍\n\n${list}`;
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        fastOutput = `Which *State* or *City* are you looking for? (e.g. Selangor, Puchong) — or reply *full list* to see all branches! 📍`;
        isFastPath = true;
      }
    }
  }

  // PROMOTIONS
  else if (isPromo) {
    const promos = crmPromos;
    if (promos.length > 0) {
      const list = promos.map(p => `🎁 *${p.title}*${p.description && p.description !== '-' ? '\n' + p.description : ''}`).join('\n\n');
      const firstImg = promos.find(p => p.image_url)?.image_url;
      if (firstImg) {
        mediaUrl = firstImg;
        hasMedia = true;
      }
      const imgTag = firstImg ? `[MEDIA_IMAGE: ${firstImg}]\n` : '';
      fastOutput = `${imgTag}Here are our latest promotions! 🎁\n\n${list}`;
      isFastPath = true;
    } else {
      fastOutput = `There are no new promotions listed at the moment. Stay tuned! 😊`;
      isFastPath = true;
    }
  }

  // CAMPAIGNS
  else if (isCampaign) {
    const camps = crmCampaigns;
    if (camps.length > 0) {
      const list = camps.map(c => `🎯 *${c.title}*${c.trigger_value ? ' — Trigger: RM ' + c.trigger_value : ''}`).join('\n');
      const firstImg = camps.find(c => c.image_url)?.image_url;
      if (firstImg) {
        mediaUrl = firstImg;
        hasMedia = true;
      }
      const imgTag = firstImg ? `[MEDIA_IMAGE: ${firstImg}]\n` : '';
      fastOutput = `${imgTag}Here are our ongoing campaigns! 🌟\n\n${list}`;
      isFastPath = true;
    } else {
      fastOutput = `There are no active campaigns running at the moment. Check back soon! ✨`;
      isFastPath = true;
    }
  }

  // POINTS & BALANCE
  else if (isBalance) {
    if (isMember) {
      fastOutput = `Here is your reward balance, ${memberName}! 🌟\n\n🪙 *Points:* ${points} pts\n💵 *Cash Rebate:* ${cashRebate}\n🎟️ *Active Vouchers:* ${vouchersCount}`;
    } else {
      fastOutput = `You're currently browsing as a guest! Reply *Sign up* anytime to earn points and vouchers on every visit. ✨`;
    }
    isFastPath = true;
  }

  // VOUCHERS
  else if (isVoucher) {
    if (isMember) {
      const activeVouchers = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers : [];
      if (activeVouchers.length > 0) {
        const list = activeVouchers.map(v => `🎁 *${v.title}* — Code: \`${v.code || v.voucher_code}\`\nValid till: ${v.expiry_date || 'N/A'}`).join('\n\n');
        fastOutput = `Here are your active vouchers! 🎟️\n\n${list}`;
      } else {
        fastOutput = `You don't have any active vouchers right now. Check our promotions for latest offers! 🎁`;
      }
    } else {
      fastOutput = `Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨`;
    }
    isFastPath = true;
  }

  // MEMBER QR CARD (Secure authenticated QR endpoint)
  else if (isQR) {
    if (isMember) {
      const qrUrl = checkCRM.qr_code_url || `${gatewayBaseUrl}/api/v2/member_qr/${phone}.png`;
      mediaUrl = qrUrl;
      hasMedia = true;
      fastOutput = `[MEDIA_IMAGE: ${qrUrl}]\nHere is your official Member Card, ${memberName}! 🪪\n\n• Member ID: \`${memberId}\`\n• Tier: ${checkCRM.tier_name || 'Member'}\n\nScan at counter to earn points! ✨`;
    } else {
      fastOutput = `Reply *Sign up* to get your official Member Card and start earning points! Takes under a minute. ✨`;
    }
    isFastPath = true;
  }

  // STAMPS
  else if (isStamp) {
    if (isMember) {
      const currentStamps = checkCRM.stamps ?? 0;
      const targetStamps = checkCRM.stamps_target ?? 10;
      fastOutput = `You currently have *${currentStamps} / ${targetStamps}* stamps! 🎯`;
    } else {
      fastOutput = `Digital stamps are exclusive to members! Reply *Sign up* to start collecting stamps. 🎯`;
    }
    isFastPath = true;
  }

  // VIEW PROFILE
  else if (isProfileView && isMember) {
    const stateDisp = checkCRM.state || 'None';
    const bdayDisp = checkCRM.birthday || 'None';
    fastOutput = `👤 *${memberName}*\n• Mobile: ${phone}\n• Birthday: ${bdayDisp}\n• State: ${stateDisp}`;
    isFastPath = true;
  }
}

return {
  json: {
    is_fast_path: isFastPath,
    isFastPath: isFastPath,
    fastOutput: fastOutput,
    output: fastOutput,
    text: fastOutput,
    has_media: hasMedia,
    hasMedia: hasMedia,
    media_url: mediaUrl,
    mediaUrl: mediaUrl,
    isRegistrationSubmission,
    registrationData,
    phone,
    memberName,
    isMember,
    isGuest
  }
};
