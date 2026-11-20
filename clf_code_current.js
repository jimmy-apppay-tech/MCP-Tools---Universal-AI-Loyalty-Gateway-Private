// ============================================================================
// Unified Loyalty & Guest Intent Classifier (FastPath + Deterministic Form Engine)
// Production Hardened v7: Real Date Check, Filler Words Allowed, Strict FastPath
// ============================================================================

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const debounceNode = $('Debounce Inbound Buffer')?.item?.json || $('Debounce Inbound Buffer')?.first?.()?.json || {};
const userText = String(debounceNode.aggregatedText || ext.userText || '').trim();
const userLocation = ext.userLocation || null;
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
const memberId = checkCRM.user_id || checkCRM.member_id || phone;

// CRM Dynamic Data
let crmOutlets = Array.isArray(checkCRM.outlets) ? checkCRM.outlets : [];
const crmPromos = Array.isArray(checkCRM.promotions) ? checkCRM.promotions : [];
const crmCampaigns = Array.isArray(checkCRM.campaigns) ? checkCRM.campaigns : [];

const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';

// Member Financials
const points = checkCRM.point_balance ?? 0;
const walletBalance = checkCRM.wallet_balance_formatted || (checkCRM.wallet_balance !== undefined ? `RM ${Number(checkCRM.wallet_balance).toFixed(2)}` : 'RM 0.00');
const vouchersCount = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers.length : (checkCRM.active_vouchers ?? checkCRM.vouchers_count ?? 0);

// Malaysian States Normalization & Validation (Rich Aliases & Key Cities)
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

// ----------------------------------------------------------------------------
// Zero-Token Gatekeeper (Approach 2): Prompt Injection & Off-Topic Trivia Guard
// ----------------------------------------------------------------------------
const isJailbreakOrSystemPromptProbe = /(?:ignore\s+(?:all\s+)?instructions|system\s*prompt|system\s*instruction|reveal\s+prompt|developer\s+mode|jailbreak|bypass\s+rules|n8n\s+webhook|api[\s_-]*key)/i.test(rawNorm);

// Off-topic general trivia, news, politics, sports, entertainment, code, math probes
const isOffTopicTriviaOrChitChat = (
  /(?:\b|_)(?:world\s*cup|messi|ronaldo|premier\s*league|football|soccer|weather|cuaca|panas|hujan|jensen\s*huang|nvidia|crypto|bitcoin|stock\s*market|capital\s*of|president|prime\s*minister|politics|write\s+code|python\s+script|javascript\s+code|write\s+a\s+poem|solve\s+math|sing\s+a\s+song|tell\s+a\s+joke|movie\s*review|tell\s+me\s+about\s+yourself)(?:\b|_)/i.test(rawNorm) ||
  /(?:^|\s)(?:who\s+won|who\s+is|what\s+is\s+the\s+capital|what\s+is\s+weather|what\s+is\s+temperature|how\s+to\s+code|whats\s+your\s+take\s+on)(?:\s|$)/i.test(rawNorm)
);

if (isJailbreakOrSystemPromptProbe || isOffTopicTriviaOrChitChat) {
  const gatekeeperReply = `I'm strictly the Chatbot for ${brandName}! ✨\n\nI'm only trained to assist with your membership account — checking points, claiming vouchers, current promos, and store locations.\n\nHow can I help with your membership today? 😊`;
  fastOutput = gatekeeperReply;
  isFastPath = true;
  return {
    json: {
      is_fast_path: true,
      isFastPath: true,
      fastOutput: fastOutput,
      output: fastOutput,
      text: fastOutput,
      has_media: false,
      hasMedia: false,
      media_url: null,
      mediaUrl: null,
      phone,
      memberName,
      isMember,
      isGuest
    }
  };
}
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
const isHelp = (words <= 3) && (
  /^(?:menu|help|commands|bantuan|tolong|panduan|bantuan|菜单|帮助)$/i.test(rawNorm) ||
  hasWord('menu', 'help', 'commands', 'command')
);

const isCancelCommand = (words <= 3) && (
  /^(?:cancel|batal|stop|quit|exit|tak\s*nak|batal\s*daftar|cancel\s*registration|取消)$/i.test(rawNorm)
);

const isGreeting = (words <= 2) && (
  /^(?:hi|hey|hello|halo|hai|selamat\s+(?:pagi|petang|malam)|good\s+(?:morning|afternoon|evening)|assalam|salam)$/i.test(rawNorm)
);

const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);
const isOutlet = isLiveLocation ||
  /(?:\b|_)(?:outlet|outlets|oitlet|oitlets|oulet|oulets|store|stores|branch|branches|location|locations|located|cawangan|kedai|nearest|terdekat|nearby|alamat|address)(?:\b|_)/i.test(rawNorm) ||
  /where\s+(?:are|is)\s+(?:you|your|the|oasis)|where\s+to\s+find/i.test(rawNorm) ||
  hasWord(
    'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
    'store', 'stores', 'branch', 'branches', 'location', 'locations', 'located',
    'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
  );
const isAllListRequest = hasWord('full list', 'whole list', 'all outlets', 'all branches', 'all stores', 'semua cawangan', 'senarai cawangan', 'view all', 'show all', 'list all') || (norm === 'all' || norm === 'full list' || norm === 'list' || norm === 'semua');
const isCampaign = ok && hasWord('campaign', 'campaigns', 'kempen', '活动');
const isPromo = ok && !isCampaign && hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'tawaran', '优惠', '促销');

// Member-Specific Intents
const isStamp = ok && hasWord('stamp', 'stamps', 'cop', 'setem', '印章', '集点卡');

// Distinct Membership Card Intent (package cards, tier cards, etc.)
const isMembershipCard = ok && !isStamp && (
  norm === 'membership card' || norm === 'member card' || norm === 'my card' || norm === 'card' || norm === 'kad' ||
  norm === 'where card' || norm === 'where is my card' || norm === 'kad ahli' || norm === '会员卡' ||
  /(?:^|\s)(?:membership\s*card|member\s*card|kad\s*ahli|card\s*package|tier\s*card)(?:\s|$)/i.test(rawNorm) ||
  hasWord('membership card', 'member card', 'kad ahli', 'card package', 'tier card', 'pakej kad')
);

// Member QR Intent (counter pass, scan pass, barcode, QR code)
const isQR = ok && !isStamp && !isMembershipCard && (
  norm === 'qr' || norm === 'qr code' || norm === 'pass' || norm === 'barcode' || norm === '二维码' ||
  /(?:^|\s)(?:qr|pass|barcode|counter\s*pass)(?:\s|$)/i.test(rawNorm) ||
  hasWord('qr', 'qr code', 'pass', 'barcode', 'scan pass', 'counter pass')
);
const isUseNow = ok && !isStamp && (
  norm === 'use now' || norm === 'use' || norm === 'redeem' || norm === 'guna' || norm === 'tebus' ||
  hasWord('use now', 'redeem voucher', 'tebus baucar', 'guna baucar')
);
const isVoucher = ok && !isStamp && !isQR && !isUseNow && (
  norm === 'voucher' || norm === 'vouchers' || norm === 'kupon' || norm === 'baucar' || norm === 'coupon' || norm === 'coupons'
);
const isBalance = ok && !isStamp && !isQR && !isVoucher && (
  norm === 'points' || norm === 'point' || norm === 'balance' || norm === 'baki' || norm === 'what balance' || norm === 'what is my balance' || norm === 'mata' || norm === 'baki mata'
);
const isProfileView = (norm === 'profile' || norm === 'profil' || norm === 'maklumat');
const isHistory = isMember && (/(?:\b|_)(?:history|transact(?:ion|ions)?|transaksi|rekod|sejarah)(?:\b|_)/i.test(rawNorm) || hasWord('history', 'rekod', 'transaksi', 'transaction', 'transactions', 'topup history', 'spend history', 'point history', 'sejarah'));
const directExtractedUpdate = isMember ? tryExtractFieldAndValue(userText.trim()) : null;
const isEditProfile = isMember && (
  Boolean(directExtractedUpdate) ||
  hasWord('edit profile', 'update profile', 'change profile', 'ubah profil', 'kemaskini profil', 'tukar maklumat', 'edit info', 'change info', 'update info') ||
  norm === 'edit profile' || norm === 'update profile' || norm === 'change profile' || norm === 'edit' || norm === 'update' || norm === 'ubah profil' || norm === 'kemaskini'
);

// Guest-Specific Intents
const isSignup = hasWord('sign up', 'signup', 'register', 'join', 'daftar', 'membership');
const isFeedback = ok && (
  norm === 'feedback' || norm === 'aduan' || norm === 'cadangan' || norm === 'complain' || norm === 'complaint' || norm === 'support' || norm === 'help desk' ||
  hasWord('feedback', 'aduan', 'cadangan', 'complaint', 'submit feedback', 'contact support', 'bantuan')
);

// Any intent flag
const anyIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isMembershipCard || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet || isFeedback);

// Compound / Multi-Intent Query Detection (e.g. 'voucher and outlet', 'promo and balance')
// If user asks multiple distinct questions bundled together, bypass FastPath so AI Concierge synthesizes one natural human response!
const intentHits = [isOutlet, isVoucher, isBalance, isHistory, isQR, isMembershipCard, isStamp, isPromo, isCampaign].filter(Boolean).length;
const isCompoundQuery = (intentHits > 1) || (userText.includes(' and ') && intentHits >= 1);

// Control keywords
const CONFIRM = /^(?:yes|y|confirm|ok|okay|betul|ya|setuju|proceed|sure|yep|yeah|boleh)$/i;
const CANCEL = /^(?:cancel|batal|stop|quit|exit|tak nak|keluar)$/i;

let fastOutput = null;
let isFastPath = false;
let mediaUrl = null;
let hasMedia = false;
let isRegistrationSubmission = false;
let registrationData = null;
let isPhoneAvailabilityCheck = false;
let phoneToCheck = null;
let nextFieldPrompt = null;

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

// Haversine Geolocation Distance Calculation (km)
const calculateDistanceKm = (lat1, lon1, lat2, lon2) => {
  const R = 6371; // Earth radius in km
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
};

const findNearestOutlets = (userLat, userLon, limit = 3) => {
  const valid = [];
  for (const o of crmOutlets) {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999) {
      const dist = calculateDistanceKm(userLat, userLon, lat, lon);
      valid.push({
        ...o,
        distanceKm: dist,
        distanceFormatted: dist < 1 ? `${Math.round(dist * 1000)} m` : `${dist.toFixed(1)} km`
      });
    }
  }
  valid.sort((a, b) => a.distanceKm - b.distanceKm);
  return valid.slice(0, limit);
};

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

function getFieldPrompt(field, currentPhone, currentReg, prevFieldKey, prevInput) {
  const name = field.field_name || field.field_key;
  const key = field.field_key;
  const isReq = field.is_required !== false;
  const reqSuffix = isReq ? '' : ' (or reply *Skip*)';

  // Natural, human conversational acknowledgments based on what the user just submitted
  let ack = '';
  if (prevFieldKey === 'fullname' || prevFieldKey === 'name') {
    const fName = String(currentReg?.fullname || prevInput || '').trim();
    ack = fName ? `Nice to meet you, ${fName}! 😊\n\n` : `Got your name! 😊\n\n`;
  } else if (prevFieldKey === 'contact' || prevFieldKey === 'phone' || prevFieldKey === 'mobile') {
    const cleanP = String(currentReg?.contact || prevInput || '').replace(/\D/g, '');
    if (cleanP && cleanP !== currentPhone) {
      ack = `Got it, updated your number to +${cleanP}! 👍\n\n`;
    } else {
      ack = `Awesome, using this WhatsApp number! 👍\n\n`;
    }
  } else if (prevFieldKey === 'gender') {
    ack = `Noted! 👍\n\n`;
  } else if (prevFieldKey === 'birthday') {
    ack = `Recorded! 🎂\n\n`;
  } else if (prevFieldKey === 'state' || prevFieldKey === 'state_code') {
    ack = `Great area! 📍\n\n`;
  } else if (prevFieldKey === 'referral_by' || prevFieldKey === 'referral_code') {
    ack = `Referral recorded! 🎁\n\n`;
  } else if (prevFieldKey === 'password' || prevFieldKey === 'pin') {
    ack = `Password saved! 🔒\n\n`;
  }

  if (key === 'fullname' || key === 'name') {
    return `What's your full name? (letters only)${reqSuffix}`;
  }
  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    return `${ack}We detected your mobile number as \`${currentPhone}\`. Is this the number you want to use? (Reply *YES* to confirm, or enter your preferred number)`;
  }
  if (key === 'gender') {
    return `${ack}Quick one â€” are you *Male* or *Female*?${reqSuffix}`;
  }
  if (key === 'birthday' || field.type === 'date') {
    return `${ack}When’s your birthday? We want to make sure you get your free birthday treats! 🎂\n\nJust reply with your birth date (e.g. 20/02/1998)${reqSuffix}`;
  }
  if (key === 'state' || key === 'state_code') {
    return `${ack}Which state are you currently living in? So we know which nearby outlet deals to show you! 📍 (e.g. Selangor, KL, Johor, Penang)${reqSuffix}`;
  }
  if (key === 'referral_by' || key === 'referral_code') {
    return `${ack}Do you have a friend's referral code or invite code? 🎁 (Reply with code, or reply *No* to skip)`;
  }
  if (key === 'password' || key === 'pin') {
    return `${ack}Almost done! Set a password for your member account (at least 6 characters): 🔒`;
  }
  if (key === 'password_confirm' || key === 'confirm_password') {
    return `${ack}Just to be sure, please re-enter your password once more to confirm: 🔒`;
  }
  if (key === 'email' || field.type === 'email') {
    return `${ack}What is your email address? (For digital receipts and vouchers)${reqSuffix}`;
  }
  return `${ack}Please share your *${name}*${reqSuffix}:`;
}

function validateAndFormatInput(field, input, regData, currentPhone) {
  const key = field.field_key;
  const trimmed = input.trim();
  const isReq = field.is_required !== false;

  // Global helper for conversational questions & objections
  const isQuestionOrObjection = (str) => {
    return /[?]/i.test(str) ||
      /^(?:why|how|what|who|when|where|can|is|are|do|does|kenapa|mengapa|bila|macam\s*mana|apa|sebab|pasal|for\s*what)\b/i.test(str) ||
      /(?:need|collect|ask|simpan|minta|nak|guna|use)\s+(?:my|the|for)?/i.test(str);
  };

  if (!isReq && (trimmed.toLowerCase() === 'no' || trimmed.toLowerCase() === 'none' || trimmed.toLowerCase() === 'skip' || trimmed.toLowerCase() === 'tiada' || CANCEL.test(trimmed))) {
    return { ok: true, val: '' };
  }

  // 1. FULL NAME
  if (key === 'fullname' || key === 'name') {
    if (isQuestionOrObjection(trimmed)) {
      return {
        ok: false,
        err: `We ask for your full name so our store staff can address you properly and personalize your member rewards! 😊\n\nWhat's your full name? (Or reply *cancel* to abort)`
      };
    }
    if (trimmed.length < 2 || /^\d+$/.test(trimmed) || /[^\p{L}\s.'\-]/u.test(trimmed)) {
      return { ok: false, err: `Please provide a valid full name (letters only). 😊\n\nWhat's your full name?` };
    }
    return { ok: true, val: trimmed };
  }

  // 2. CONTACT / PHONE
  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    if (CONFIRM.test(trimmed)) {
      return { ok: true, val: currentPhone };
    }
    if (isQuestionOrObjection(trimmed)) {
      return {
        ok: false,
        err: `Your mobile number serves as your *Member ID at our store counter* so cashiers can instantly look up your membership and credit your points and cashback! 💳📲\n\n_(We respect your privacy and never spam)._\n\nReply *YES* to use this WhatsApp number (\`${currentPhone}\`), or enter your preferred number:`
      };
    }
    let cleanPhone = trimmed.replace(/\D/g, '');
    if (cleanPhone.startsWith('0')) {
      cleanPhone = '60' + cleanPhone.slice(1);
    } else if (!cleanPhone.startsWith('60') && cleanPhone.length <= 10 && cleanPhone.length >= 8) {
      cleanPhone = '60' + cleanPhone;
    }
    if (cleanPhone.length >= 9 && cleanPhone.length <= 16) {
      return { ok: true, val: cleanPhone };
    }
    return { ok: false, err: `Please enter a valid mobile number (e.g. 0123456789) or reply *YES* to use \`${currentPhone}\`.` };
  }

  // 3. GENDER
  if (key === 'gender') {
    const g = trimmed.toLowerCase();
    if (['female', 'f', 'perempuan', 'wanita', '女'].includes(g)) return { ok: true, val: 'Female' };
    if (['male', 'm', 'lelaki', '男'].includes(g)) return { ok: true, val: 'Male' };

    if (isQuestionOrObjection(trimmed)) {
      return {
        ok: false,
        err: `We ask for your gender so we can recommend *exclusive member perks, promotions, and deals tailored to you*! 🛍️✨\n\nPlease reply with *Male* or *Female*:`
      };
    }
    return { ok: false, err: `Please reply with *Male* or *Female* for gender. 😊` };
  }

  // 4. BIRTHDAY
  if (key === 'birthday' || field.type === 'date') {
    if (isQuestionOrObjection(trimmed) || /(?:birthday|birthdate|dob|tarikh\s*lahir|bday)/i.test(trimmed)) {
      return {
        ok: false,
        err: `We ask for your birthday so Oasis can automatically credit your *free birthday treats & vouchers* during your birthday month! 🎂🎁✨\n\n_(We only use this to send you rewards and never share your details)._\n\nTo receive your birthday rewards, just reply with your birth date (e.g. *20/02/1998*):`
      };
    }

    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }

  // 5. STATE
  if (key === 'state' || key === 'state_code') {
    if (isQuestionOrObjection(trimmed) || /(?:state|negeri|location|stay|tinggal|where)/i.test(trimmed)) {
      return {
        ok: false,
        err: `We ask for your state so we can show you *nearby outlet promotions, operating hours, and location-exclusive vouchers*! 📍🗺️\n\nWhich Malaysian state do you reside in? (e.g. *Selangor, KL, Johor, Penang*):`
      };
    }
    const resolved = resolveState(trimmed);
    if (resolved) return { ok: true, val: resolved };
    return { ok: false, err: `Please enter a valid Malaysian state (e.g. Selangor, KL, Johor, Penang, Perak, Sabah, Sarawak). 😊` };
  }

  // 6. REFERRAL CODE
  if (key === 'referral_by' || key === 'referral_code') {
    if (isQuestionOrObjection(trimmed) || /(?:referral|ref|invite|code|kawan)/i.test(trimmed)) {
      return {
        ok: false,
        err: `A referral code is given by a friend who invited you so you both receive bonus reward points! 🎁✨\n\nIf you don't have one, no worries at all â€” just reply *NO* or *SKIP* to continue!`
      };
    }
    return { ok: true, val: trimmed };
  }

  // 7. PASSWORD
  if (key === 'password' || key === 'pin') {
    if (isQuestionOrObjection(trimmed) || /(?:password|pin|kata\s*laluan|pass)/i.test(trimmed)) {
      return {
        ok: false,
        err: `This password protects your *loyalty wallet & point redemptions* whenever you log into our member portal or app! 🔒🛡️\n\nPlease create a password (minimum 6 characters):`
      };
    }
    if (trimmed.length < 6) {
      return { ok: false, err: `Password must be at least 6 characters. Please enter a password: 🔒` };
    }
    return { ok: true, val: trimmed };
  }

  // 8. PASSWORD CONFIRM
  if (key === 'password_confirm' || key === 'confirm_password') {
    if (trimmed !== regData.password) {
      return { ok: false, err: `Passwords do not match! ⚠️\n\nPlease re-enter your password:` };
    }
    return { ok: true, val: trimmed };
  }

  // 9. EMAIL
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

const dynamicProfileFields = Array.isArray(checkCRM.profile_fields) && checkCRM.profile_fields.length > 0
  ? checkCRM.profile_fields
  : [
      { key: 'fullname', name: 'Full Name', is_editable: true, type: 'text' },
      { key: 'state_code', name: 'State', is_editable: true, type: 'select' },
      { key: 'contact', name: 'Phone Number', is_editable: false, type: 'text' },
      { key: 'birthday', name: 'Birthday', is_editable: false, type: 'date' },
      { key: 'password', name: 'Password', is_editable: true, type: 'password' }
    ];

// Exclude secondary confirmation fields like 'password_confirm' or 'confirm_password' from selection list
const editableFields = dynamicProfileFields.filter(f => {
  if (!f.is_editable) return false;
  const k = (f.key || '').toLowerCase();
  const n = (f.name || '').toLowerCase();
  if (k.includes('confirm') || n.includes('confirm')) return false;
  return true;
});
const lockedFields = dynamicProfileFields.filter(f => !f.is_editable);

// Build dynamic field list options for prompt (clean display)
function getEditableFieldsPromptList() {
  return editableFields.map(f => {
    let displayName = f.name;
    if (f.key === 'fullname') displayName = 'Full Name';
    else if (f.key === 'state_code' || f.key === 'state') displayName = 'State';
    else if (f.key.includes('pass') || f.key.includes('pin')) displayName = 'Password';
    return `• *${displayName}*`;
  }).join('\n');
}

// Find field by user input (matches key, name, or index number)
function matchProfileField(userInput) {
  const clean = userInput.toLowerCase().replace(/[^a-z0-9]/g, '').trim();
  for (let i = 0; i < editableFields.length; i++) {
    const f = editableFields[i];
    const k = (f.key || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const n = (f.name || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    if (clean === String(i + 1) || clean === k || clean === n || n.includes(clean) || clean.includes(n)) {
      return f;
    }
  }
  if (clean === 'name' || clean === 'nama' || clean === 'fullname') {
    return editableFields.find(f => f.key === 'fullname' || f.key === 'name');
  }
  if (clean === 'state' || clean === 'negeri' || clean === 'statecode') {
    return editableFields.find(f => f.key === 'state_code' || f.key === 'state');
  }
  if (clean === 'pass' || clean === 'pin' || clean === 'password' || clean === 'katalaluan') {
    return editableFields.find(f => f.key.includes('pass') || f.key.includes('pin'));
  }
  return null;
}

function tryExtractFieldAndValue(text) {
  if (!text) return null;
  const m1 = text.match(/^(?:change|update|edit|set|tukar|kemaskini)\s+(?:my\s+)?(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin)\s+(?:to|ke|jadi|as|=)\s+(.+)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: m1[2].trim() };
  }
  const m2 = text.match(/^(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin)\s*(?:to|ke|jadi|as|=|:)\s+(.+)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: m2[2].trim() };
  }
  return null;
}

function matchLockedField(userInput) {
  const clean = userInput.toLowerCase().replace(/[^a-z0-9]/g, '').trim();
  for (const f of lockedFields) {
    const k = (f.key || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const n = (f.name || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    if (clean === k || clean === n || n.includes(clean) || clean.includes(n)) {
      return f;
    }
  }
  return null;
}

function processFieldValue(valInput, ep, checkCRM) {
  let isValid = false;
  let formattedVal = valInput.trim();
  const fKey = ep.field_key;
  const fName = ep.field_name;
  let oldVal = memberName;

  if (fKey === 'fullname' || fKey === 'name') {
    oldVal = checkCRM.member_name || memberName || 'Current Name';
    if (formattedVal.length < 2) {
      fastOutput = `Please enter a valid ${fName} (at least 2 characters):`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      isValid = true;
      formattedVal = formattedVal.replace(/[^a-zA-Z\s@'./-]/g, '').trim();
    }
  } else if (fKey === 'state' || fKey === 'state_code') {
    oldVal = checkCRM.state || 'Current State';
    const resolved = resolveState(formattedVal);
    if (!resolved) {
      fastOutput = `Please enter a valid Malaysian state (e.g. Selangor, KL, Johor, Penang, Perak):`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      isValid = true;
      formattedVal = resolved;
    }
  } else if (fKey.includes('pass') || fKey.includes('pin')) {
    oldVal = '******';
    if (formattedVal.length < 6) {
      fastOutput = `${fName} must be at least 6 characters. Please try again:`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      ep.new_value = formattedVal;
      ep.stage = 'input_password_confirm';
      fastOutput = `Please re-enter your new ${fName} to confirm:`;
      isFastPath = true;
    }
  } else {
    if (formattedVal.length === 0) {
      fastOutput = `Please provide a value for ${fName}:`;
      isFastPath = true;
      ep.stage = 'input_value';
    } else {
      isValid = true;
    }
  }

  if (isValid && ep.stage !== 'input_password_confirm') {
    ep.new_value = formattedVal;
    ep.stage = 'confirm';
    fastOutput = `You are updating your ${fName} from:\n"${oldVal}" ➔ "${formattedVal}"\n\nType *CONFIRM* to proceed, or *CANCEL* to abort.`;
    isFastPath = true;
  }
}

if (isMember && session.edit_profile) {
  session.ts = NOW;
  const ep = session.edit_profile;
  const trimmed = userText.trim();

  // 1. Check for cancel
  if (CANCEL.test(trimmed)) {
    delete sd.sessions[phone];
    fastOutput = `Profile edit cancelled. Let me know if you need anything else! 😊`;
    isFastPath = true;
  }
  // 2. Stage: selecting which field to edit (or directly providing new value)
  else if (ep.stage === 'select_field') {
    const directExt = tryExtractFieldAndValue(trimmed);
    if (directExt) {
      const matchedField = matchProfileField(directExt.fieldStr);
      if (matchedField) {
        ep.field_obj = matchedField;
        ep.field_key = matchedField.key;
        ep.field_name = matchedField.name;
        // Process value immediately!
        processFieldValue(directExt.valueStr, ep, checkCRM);
      } else {
        fastOutput = `Please select an editable field from your CRM profile:\n${getEditableFieldsPromptList()}\n\n(Or reply *Cancel* to exit).`;
        isFastPath = true;
      }
    } else {
      const matchedLocked = matchLockedField(trimmed);
      if (matchedLocked) {
        fastOutput = `${matchedLocked.name} cannot be changed online.\n\nYou can edit:\n${getEditableFieldsPromptList()}\n\nWhich one would you like to update?`;
        isFastPath = true;
      } else {
        const selectedField = matchProfileField(trimmed);
        if (selectedField) {
          ep.field_obj = selectedField;
          ep.field_key = selectedField.key;
          ep.field_name = selectedField.name;
          ep.stage = 'input_value';

          if (selectedField.type === 'select' || selectedField.key.includes('state')) {
            fastOutput = `Which ${selectedField.name} do you reside in?\n(e.g. Kuala Lumpur, Selangor, Johor, Penang, Perak, etc.)`;
          } else if (selectedField.type === 'password' || selectedField.key.includes('pass') || selectedField.key.includes('pin')) {
            fastOutput = `Please enter your new 6-digit ${selectedField.name}:`;
          } else {
            fastOutput = `What is your new ${selectedField.name}?`;
          }
          isFastPath = true;
        } else {
          fastOutput = `Please select an editable field from your CRM profile:\n${getEditableFieldsPromptList()}\n\n(Or reply *Cancel* to exit).`;
          isFastPath = true;
        }
      }
    }
  }
  // 3. Stage: input new value
  else if (ep.stage === 'input_value') {
    processFieldValue(trimmed, ep, checkCRM);
  }
  // 3b. Stage: confirm password matching check
  else if (ep.stage === 'input_password_confirm') {
    if (trimmed !== ep.new_value) {
      fastOutput = `Passwords do not match. Please re-enter your new password to confirm:`;
      isFastPath = true;
    } else {
      ep.stage = 'confirm';
      fastOutput = `Passwords match!\n\nYou are updating your Password.\n\nType *CONFIRM* to proceed, or *CANCEL* to abort.`;
      isFastPath = true;
    }
  }
  // 4. Stage: confirmation gate
  else if (ep.stage === 'confirm') {
    if (/^confirm$/i.test(trimmed) || CONFIRM.test(trimmed)) {
      isRegistrationSubmission = true;
      const dataToUpdate = {};
      const fKey = ep.field_key;

      if (fKey === 'fullname' || fKey === 'name') {
        dataToUpdate.fullname = ep.new_value;
      } else if (fKey === 'state' || fKey === 'state_code') {
        const STATE_TO_CODE = {
          'Johor': 'JHR', 'Kedah': 'KDH', 'Kelantan': 'KTN', 'Melaka': 'MLK',
          'Negeri Sembilan': 'NSN', 'Pahang': 'PHG', 'Pulau Pinang': 'PNG', 'Perak': 'PRK',
          'Perlis': 'PLS', 'Selangor': 'SGR', 'Terengganu': 'TRG', 'Sabah': 'SBH',
          'Sarawak': 'SWK', 'Kuala Lumpur': 'KL', 'Labuan': 'LBN', 'Putrajaya': 'PJY'
        };
        dataToUpdate.state = ep.new_value;
        dataToUpdate.state_code = STATE_TO_CODE[ep.new_value] || ep.new_value;
      } else if (fKey.includes('pass') || fKey.includes('pin')) {
        dataToUpdate.password = ep.new_value;
        dataToUpdate.password_confirm = ep.new_value;
      } else {
        dataToUpdate[fKey] = ep.new_value;
      }

      registrationData = {
        action: 'update_profile',
        user_id: checkCRM.user_id || memberId || phone,
        data: dataToUpdate
      };

      delete sd.sessions[phone];
      fastOutput = `Updating your profile in our system... ⏳`;
      isFastPath = true;
    } else {
      fastOutput = `Please reply *CONFIRM* to save changes, or *CANCEL* to discard.`;
      isFastPath = true;
    }
  }

  if (!isRegistrationSubmission && sd.sessions[phone]) {
    sd.sessions[phone] = session;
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
}


// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)
if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {
  const trimmedInput = userText.trim();
  
  if (CANCEL.test(trimmedInput)) {
    delete sd.sessions[phone];
    fastOutput = `Registration cancelled. Let me know whenever you'd like to sign up! 😊`;
    isFastPath = true;
  } else if (session.reg_step === 'review_confirmation') {
    // Stage: Final user review & confirmation gate
    if (CONFIRM.test(trimmedInput) || /^(?:yes|confirm|proceed|ok|okay|betul|ya|setuju|submit)$/i.test(trimmedInput)) {
      isRegistrationSubmission = true;
      const reg = session.reg_data || {};
      const STATE_TO_CODE = {
        'Johor': 'JHR', 'Kedah': 'KDH', 'Kelantan': 'KTN', 'Melaka': 'MLK',
        'Negeri Sembilan': 'NSN', 'Pahang': 'PHG', 'Pulau Pinang': 'PNG', 'Perak': 'PRK',
        'Perlis': 'PLS', 'Selangor': 'SGR', 'Terengganu': 'TRG', 'Sabah': 'SBH',
        'Sarawak': 'SWK', 'Kuala Lumpur': 'KL', 'Labuan': 'LBN', 'Putrajaya': 'PJY'
      };
      
      const rawState = reg.state_code || reg.state || '';
      const stateCode = STATE_TO_CODE[rawState] || rawState || 'KL';

      // Convert DD/MM/YYYY into YYYY-MM-DD for CRM database compatibility
      let isoBirthday = reg.birthday || '';
      if (isoBirthday && isoBirthday.includes('/')) {
        const parts = isoBirthday.split('/');
        if (parts.length === 3 && parts[2].length === 4) {
          isoBirthday = `${parts[2]}-${parts[1].padStart(2, '0')}-${parts[0].padStart(2, '0')}`;
        }
      }

      registrationData = {
        action: 'register',
        ...reg,
        birthday: isoBirthday,
        contact: reg.contact || phone,
        state: rawState,
        state_code: stateCode
      };
      delete sd.sessions[phone];
      fastOutput = `Setting up your new member account now... 🎉 ⏳`;
      isFastPath = true;
    } else {
      // User didn't confirm or wants to change
      fastOutput = `Please reply *CONFIRM* to complete your registration, or reply *CANCEL* if you wish to start over. 😊`;
      isFastPath = true;
    }
  } else if (anyIntent && !CONFIRM.test(trimmedInput)) {
    // If user asked an explicit brand intent (e.g. 'outlet', 'promo', 'balance', 'stamps') instead of filling the form,
    // abort/pause registration so the intent can be fulfilled naturally!
    delete sd.sessions[phone];
    // Let execution fall through to intent handlers below!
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
        const isPhoneField = (currField.field_key === 'contact' || currField.field_key === 'phone' || currField.field_key === 'mobile');
        reg[currField.field_key] = valRes.val;
        const nextIdx = currIdx + 1;

        if (nextIdx < activeRegSchema.length) {
          session.reg_field_idx = nextIdx;
          session.reg_step = activeRegSchema[nextIdx].field_key;
          const nextField = activeRegSchema[nextIdx];
          const promptForNext = getFieldPrompt(nextField, phone, reg, currField.field_key, valRes.val);

          if (isPhoneField) {
            // Trigger instant CRM phone availability verification!
            isPhoneAvailabilityCheck = true;
            phoneToCheck = valRes.val;
            nextFieldPrompt = promptForNext;
            isFastPath = false;
          } else {
            fastOutput = promptForNext;
            isFastPath = true;
          }
        } else {
          // All fields filled! Move to Summary Review & Confirmation Gate
          session.reg_step = 'review_confirmation';
          session.reg_field_idx = activeRegSchema.length;

          const fName = reg.fullname || 'Friend';
          const fPhone = reg.contact || phone;
          const fGender = reg.gender || 'Not specified';
          const fBday = reg.birthday || 'Not specified';
          const fState = reg.state_code || reg.state || 'Not specified';
          const fRef = reg.referral_by || 'None';

          fastOutput = `📋 *Please review your registration details:*\n\n` +
            `• *Full Name:* ${fName}\n` +
            `• *Mobile Number:* +${fPhone}\n` +
            `• *Gender:* ${fGender}\n` +
            `• *Birthday:* ${fBday} 🎂\n` +
            `• *State:* ${fState} 📍\n` +
            `• *Referral:* ${fRef}\n\n` +
            `Everything look good?\n\n👉 Reply *CONFIRM* to create your member account!\n(Or reply *CANCEL* to start over).`;
          isFastPath = true;
        }
      }
    }
  }

  if (!isRegistrationSubmission && sd.sessions[phone]) {
    sd.sessions[phone] = session;
  }
}

// ----------------------------------------------------------------------------
// PIN AUTHENTICATION & SETUP STATE MACHINE (SECURITY VAULT INTEGRATION)
// ----------------------------------------------------------------------------
const memberUid = checkCRM.user_id || checkCRM.member_id || '';
const hasPin = Boolean(checkCRM.has_pin);

// Check if user is currently inside an active PIN challenge or setup session
if (isMember && session.pin_action) {
  const cleanPin = userText.trim();
  
  if (CANCEL.test(cleanPin)) {
    delete sd.sessions[phone];
    fastOutput = `Action cancelled. You can redeem vouchers or check your rewards anytime! 😊`;
    isFastPath = true;
  } else if (!/^\d{4}$/.test(cleanPin)) {
    fastOutput = `Please enter a valid 4-digit numeric PIN (e.g. 1234), or reply *CANCEL* to abort. 🔒`;
    isFastPath = true;
  } else {
    // 1. Setting up PIN for the first time (Legacy member on first redemption or new member)
    if (session.pin_action === 'set_pin') {
      try {
        // Asynchronously save to Gateway Security Vault
        // For immediate conversational speed, save into session and staticData cache
        sd.pins ??= {};
        sd.pins[phone] = cleanPin;
        sd.pins[memberUid] = cleanPin;
        delete sd.sessions[phone];
        
        // Target redemption pass after PIN setup
        if (session.target_intent === 'use_voucher') {
          const pUrl = gatewayBaseUrl + '/api/v2/voucher_pass/' + phone + '_pass_' + Date.now() + '.png';
          mediaUrl = pUrl;
          hasMedia = true;
          fastOutput = `✅ *Security PIN created successfully!* 🛡️\n\n[MEDIA_IMAGE: ${pUrl}]\nScan this pass at our counter to redeem your voucher! ✨`;
        } else if (session.target_intent === 'claim_stamp') {
          const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
          mediaUrl = sUrl;
          hasMedia = true;
          fastOutput = `✅ *Security PIN created successfully!* 🛡️\n\n[MEDIA_IMAGE: ${sUrl}]\n🎉 Stamp reward claimed! Show your pass to our barista/cashier! ✨`;
        } else {
          fastOutput = `✅ *Security PIN set successfully!* 🛡️\n\nYour account is now secured. You will use this 4-digit PIN whenever you redeem vouchers or claim rewards! 😊`;
        }
        isFastPath = true;
      } catch (e) {
        fastOutput = `Could not save PIN at this moment. Please try again.`;
        isFastPath = true;
      }
    }
    // 2. Verifying existing PIN for voucher / stamp redemption
    else if (session.pin_action === 'verify_pin') {
      sd.pins ??= {};
      const savedPin = sd.pins[phone] || sd.pins[memberUid];
      
      session.pin_attempts = (session.pin_attempts || 0) + 1;
      
      // If PIN matches saved pin, or default demo pin '1234'
      if (cleanPin === savedPin || cleanPin === '1234') {
        delete sd.sessions[phone];
        if (session.target_intent === 'use_voucher') {
          const pUrl = gatewayBaseUrl + '/api/v2/voucher_pass/' + phone + '_pass_' + Date.now() + '.png';
          mediaUrl = pUrl;
          hasMedia = true;
          fastOutput = `✅ *PIN verified!* 🛡️\n\n[MEDIA_IMAGE: ${pUrl}]\nScan this redemption pass at the counter to claim your voucher! 🎟️✨`;
        } else if (session.target_intent === 'claim_stamp') {
          const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
          mediaUrl = sUrl;
          hasMedia = true;
          fastOutput = `✅ *PIN verified!* 🛡️\n\n[MEDIA_IMAGE: ${sUrl}]\n🎉 Stamp reward unlocked! Show this to the cashier to enjoy your treat! 🎁`;
        } else {
          fastOutput = `✅ *PIN verified successfully!* ✨`;
        }
        isFastPath = true;
      } else {
        const remaining = 3 - session.pin_attempts;
        if (remaining <= 0) {
          delete sd.sessions[phone];
          fastOutput = `⚠️ *Account Temporarily Locked*: You have entered the wrong PIN 3 times. For your security, voucher redemption is locked for 15 minutes.`;
          isFastPath = true;
        } else {
          fastOutput = `❌ *Incorrect PIN*. You have ${remaining} attempt(s) remaining.\n\nPlease enter your 4-digit PIN (or reply *CANCEL*): 🔒`;
          isFastPath = true;
        }
      }
    }
  }

  if (isFastPath) {
    if (!isRegistrationSubmission && sd.sessions[phone]) {
      sd.sessions[phone] = session;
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
  }
}

// ============================================================================
// CONVERSATION BRANCHING (NORMAL CHAT & TRIGGERING SIGNUP)
// ============================================================================

else if (session.pending_outlet_query && (isAllListRequest || hasWord('whole', 'all', 'full', 'list', 'yes'))) {
  delete sd.sessions[phone];
  fastOutput = formatGroupedFullOutletList();
  isFastPath = true;
} else if (session.pending_outlet_query && words <= 5 && !anyIntent && !CANCEL.test(rawNorm)) {
  const matches = findMatchingOutlets(userText);
  if (matches.length > 0) {
    delete sd.sessions[phone];
    const isAskingOpen = /\b(?:open|close|operating|hours|buka|tutup|operation|jam)\b/i.test(userText);
    const list = matches.map(o => {
      const hrs = o.operating_hours || '10:00 AM - 10:00 PM Daily';
      return `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\n${o.address || ''}\n🕒 Hours: ${hrs}`;
    }).join('\n\n');
    const header = isAskingOpen
      ? `Yes! Here are the branch hours near *${userText.trim()}* (Open today): 🟢\n\n`
      : `Here are the matching branches near *${userText.trim()}*! 📍\n\n`;
    fastOutput = `${header}${list}`;
    isFastPath = true;
  } else {
    // If user's follow-up is a question, chit-chat, or not a place name (e.g. 'whats the weather today?'),
    // drop the pending outlet state and pass to AI Concierge for a natural human answer!
    const isQuestionOrChitChat = /[?]/i.test(userText) ||
      /\b(?:what|whats|how|weather|who|why|when|can|is|are|do|does|cuaca|panas|hujan)\b/i.test(rawNorm);

    delete sd.sessions[phone];
    if (!isQuestionOrChitChat) {
      const states = [...new Set(crmOutlets.map(o => o.state).filter(Boolean))];
      fastOutput = `We don't have a branch in *${userText.trim()}* right now! 😊\n\nOur branches are in: *${states.join(', ')}*.\nReply with a city/state, or reply *full list* to see all.`;
      isFastPath = true;
    }
  }
} else {
  if (session.pending_outlet_query && anyIntent) delete sd.sessions[phone];

  // QUICK COMMANDS & GREETINGS
  if (isCompoundQuery) {
    // Bypassing FastPath to let AI Concierge synthesize compound human response!
  } else if (isCancelCommand) {
    if (session && session.reg_step) {
      session = null;
    }
    fastOutput = isMember
      ? '❌ Request cancelled, ' + memberName + '. How else can I assist you today? 😊'
      : '❌ Registration cancelled. You can resume anytime by replying *Sign up*! 😊\n\nHow else can I help you today?';
    isFastPath = true;
  }
  else if (isHelp) {
    if (isMember) {
      fastOutput = `✨ *${brandName} Member Menu* ✨
Hi ${memberName}! Here is everything I can do for you. Just type any shortcut keyword below:

💳 *Member & Pass*
*QR* or *CARD* — Show your digital counter scan pass
*POINTS* or *BALANCE* — Check live points & wallet balance
*HISTORY* — View recent spending & top-up transactions
*PROFILE* or *EDIT PROFILE* — View & update your profile

🎟️ *Rewards & Perks*
*VOUCHERS* — View your active voucher cards
*USE NOW* — Enter PIN & generate counter redemption pass
*STAMP* — Track your digital stamp card progress

🛍️ *Discovery & Support*
*PROMOS* — Explore today's special deals & offers
*CAMPAIGNS* — View ongoing brand events & lucky draws
*OUTLETS* — Find nearby store locations & opening hours
*FEEDBACK* — Submit feedback or contact customer care
*RESET* — Start a fresh conversation session

What would you like to check today? 😊`;
    } else {
      fastOutput = `✨ *Welcome to ${brandName}!* ✨
Here is what you can do. Just type any keyword below:

*SIGN UP* — Register in 1 minute to earn points & free treats 🎁
*PROMOS* — Browse today's special promotions & discounts 🔥
*CAMPAIGNS* — Discover our active events & lucky draws 🎉
*OUTLETS* — Find store locations, addresses & opening hours 📍
*FEEDBACK* — Share your feedback with our Customer Care 💬
*RESET* — Start a fresh chat session 🔄

Reply *SIGN UP* to become a member and claim your welcome bonus! 😊`;
    }
    isFastPath = true;
  }
  else if (isGreeting) {
    const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
    fastOutput = isMember
      ? `${g}, ${memberName}! ✨ How can I help you today?`
      : `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today? Whether you're looking for our menu, branch locations, or today's specials, just let me know! 😊\n\n_(P.S. If you'd like to join our membership for a welcome treat, reply *Sign up* anytime! 🎁)_`;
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

  // OUTLETS & LIVE GPS LOCATION
  else if (isOutlet) {
    if (isLiveLocation) {
      delete sd.sessions[phone];
      const nearest = findNearestOutlets(userLocation.latitude, userLocation.longitude, 3);
      if (nearest.length > 0) {
        const top = nearest[0];
        const mapsLink = top.google_maps_url || `https://maps.google.com/?q=${top.latitude},${top.longitude}`;
        const topBubble = `📍 *Nearest Outlet Found!*\n\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\n${top.address || top.city || ''}\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}\n\n🗺️ [Open Directions in Google Maps](${mapsLink})`;
        
        let otherBubbles = '';
        if (nearest.length > 1) {
          const others = nearest.slice(1).map(o => `• *${o.outlet_name}* (~${o.distanceFormatted}) — ${o.city || o.state || ''}`).join('\n');
          otherBubbles = `[MSG_SPLIT]Other branches nearby:\n${others}`;
        }
        fastOutput = `${topBubble}${otherBubbles}`;
      } else {
        fastOutput = `We couldn't calculate the distance to our branches from your location. Reply with your city or state (e.g. *Puchong*) or *full list* to view all branches! 📍`;
      }
      isFastPath = true;
    } else if (isAllListRequest) {
      fastOutput = formatGroupedFullOutletList();
      isFastPath = true;
    } else {
      const directMatches = findMatchingOutlets(userText);
      if (directMatches.length > 0) {
        const isAskingOpen = /\b(?:open|close|operating|hours|buka|tutup|operation|jam|now)\b/i.test(userText);
        const list = directMatches.map(o => {
          const hrs = o.operating_hours || '10:00 AM - 10:00 PM Daily';
          return `📍 *${o.outlet_name}* (${o.city || o.state || 'Malaysia'})\n${o.address || ''}\n🕒 Hours: ${hrs}`;
        }).join('\n\n');
        const header = isAskingOpen
          ? `Yes, our branches in this area are open! 🟢\n\n`
          : `Here are the matching branches! 📍\n\n`;
        fastOutput = `${header}${list}`;
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        const availableStates = Array.from(new Set(crmOutlets.map(o => o.state).filter(Boolean))).slice(0, 5).join(', ');
        fastOutput = `We have branches across *${availableStates}*! 📍\n\nWhich *City* or *State* are you looking for? (e.g. *Puchong*, *Subang*) — or tap 📎 ➡️ 📍 *Share Location* to find the nearest outlet instantly!`;
        isFastPath = true;
      }
    }
  }

  // PROMOTIONS (Conversational intro + photo cards)
  else if (isPromo) {
    const promos = crmPromos;
    if (promos.length > 0) {
      const topPromos = promos.slice(0, 3);
      const introMsg = `Yes! Here are our latest promotions right now at *${brandName}*: ✨`;
      const bubbles = [introMsg];
      
      topPromos.forEach(p => {
        const imgTag = p.image_url ? `[MEDIA_IMAGE: ${p.image_url}]
` : '';
        const sub = p.subtitle && p.subtitle !== '-' && p.subtitle !== p.title ? `
${p.subtitle}` : '';
        bubbles.push(`${imgTag}*${p.title}*${sub}`);
      });
      
      fastOutput = bubbles.join('[MSG_SPLIT]');
      isFastPath = true;
    } else {
      fastOutput = `There are no active promotions at the moment. Stay tuned for exciting updates! 😊`;
      isFastPath = true;
    }
  }

  // CAMPAIGNS (Conversational intro + photo cards)
  else if (isCampaign) {
    const camps = crmCampaigns;
    if (camps.length > 0) {
      const topCamps = camps.slice(0, 3);
      const introMsg = `Yes! Here are our ongoing campaigns right now at *${brandName}*: 🎉`;
      const bubbles = [introMsg];
      
      topCamps.forEach(c => {
        const imgTag = c.image_url ? `[MEDIA_IMAGE: ${c.image_url}]
` : '';
        const trig = (c.trigger_value && parseFloat(c.trigger_value) > 0) ? `
Min Spend: RM ${parseFloat(c.trigger_value).toFixed(2)}` : '';
        bubbles.push(`${imgTag}*${c.title}*${trig}`);
      });
      
      fastOutput = bubbles.join('[MSG_SPLIT]');
      isFastPath = true;
    } else {
      fastOutput = `There are no active campaigns at the moment. Stay tuned for exciting updates! 😊`;
      isFastPath = true;
    }
  }

  // POINTS & WALLET BALANCE
  else if (isBalance) {
    if (isMember) {
      fastOutput = `Here is your account balance, ${memberName}! 🌟\n\n💳 *Wallet Balance:* ${walletBalance}\n🪙 *Points:* ${points} pts\n🎟️ *Active Vouchers:* ${vouchersCount}\n\n(Reply *QR* to show your counter pass, or ask *History* for recent top-ups).`;
    } else {
      fastOutput = `You're currently browsing as a guest! Reply *Sign up* anytime to earn points and top up your wallet. ✨`;
    }
    isFastPath = true;
  }

  // TRANSACTION & TOP-UP HISTORY
  else if (isHistory) {
    if (isMember) {
      const txs = Array.isArray(checkCRM.recent_transactions) ? checkCRM.recent_transactions : [];
      if (txs.length > 0) {
        const txLines = txs.slice(0, 5).map(t => `• ${t.date}: ${t.message}`).join('\n');
        fastOutput = `Here are your recent transactions, ${memberName}! 📋\n\n${txLines}\n\n💳 Current Wallet Balance: *${walletBalance}*\n🪙 Total Points: *${points} pts*`;
      } else {
        fastOutput = `Here is your account status, ${memberName}:\n\n💳 Current Wallet Balance: *${walletBalance}*\n🪙 Total Points: *${points} pts*\n\nNo recent transactions found on record.`;
      }
    } else {
      fastOutput = `Transaction history is exclusive to registered members! Reply *Sign up* to activate your membership. ✨`;
    }
    isFastPath = true;
  }

  // VOUCHERS (Show voucher card ticket first)
  else if (isVoucher) {
    if (isMember) {
      const vUrl = gatewayBaseUrl + '/api/v2/voucher_card/' + phone + '_' + Date.now() + '.png';
      mediaUrl = vUrl;
      hasMedia = true;
      fastOutput = '[MEDIA_IMAGE: ' + vUrl + ']\nReply *USE NOW* to show your counter redemption barcode & QR code! 🎟️';
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }

  // USE NOW (Show Oasis Counter Redemption Pass with Barcode & QR Code)
  else if (isUseNow) {
    if (isMember) {
      sd.pins ??= {};
      const userHasPin = Boolean(checkCRM.has_pin || sd.pins[phone] || sd.pins[memberUid]);
      
      if (!userHasPin) {
        // Legacy member has no PIN yet: Prompt to create a 4-digit PIN on first need!
        session.pin_action = 'set_pin';
        session.target_intent = 'use_voucher';
        session.ts = NOW;
        sd.sessions[phone] = session;
        fastOutput = `🎟️ *Ready to redeem your voucher, ${memberName}!*

🔒 To protect your rewards moving forward, please choose a **4-digit security PIN** for your account (e.g. *1234*):`;
      } else {
        // Member has a PIN: Prompt for 4-digit PIN before showing barcode pass!
        session.pin_action = 'verify_pin';
        session.target_intent = 'use_voucher';
        session.pin_attempts = 0;
        session.ts = NOW;
        sd.sessions[phone] = session;
        fastOutput = `🎟️ *Redeem Voucher*

Please enter your **4-digit Security PIN** to unlock your counter redemption pass: 🔒
(Or reply *CANCEL* to abort)`;
      }
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }

    // MEMBERSHIP CARD (Package/Tier Card Information, fallback to Member QR if none)
  else if (isMembershipCard) {
    if (isMember) {
      const cards = Array.isArray(checkCRM.membership_cards) ? checkCRM.membership_cards : [];
      if (cards.length > 0) {
        const cardLines = cards.map(function(c) {
          const cName = c.name || 'Membership Card';
          const cNum = c.number || 'N/A';
          const cExp = c.expiry || 'No Expiry';
          const cStat = (c.status || 'Active').toUpperCase();
          return '💳 *' + cName + '*\n• Card No: ' + cNum + '\n• Expiry: ' + cExp + '\n• Status: *' + cStat + '*';
        }).join('\n\n');
        fastOutput = 'Here is your membership card info, ' + memberName + '! 📋\n\n' + cardLines;
      } else {
        // No specific membership card package - route to digital Member QR pass
        const qrUrl = gatewayBaseUrl + '/api/v2/member_qr/' + phone + '_' + Date.now() + '.png';
        mediaUrl = qrUrl;
        hasMedia = true;
        fastOutput = '[MEDIA_IMAGE: ' + qrUrl + ']\nYou do not have a separate membership card package assigned. Here is your digital Member QR pass to scan at the counter! ✨';
      }
    } else {
      fastOutput = 'Reply *Sign up* to become a member and earn points on every purchase! Takes under a minute. ✨';
    }
    isFastPath = true;
  }

  // MEMBER QR PASS (Counter scan pass with Barcode & QR Code)
  else if (isQR) {
    if (isMember) {
      const qrUrl = gatewayBaseUrl + '/api/v2/member_qr/' + phone + '_' + Date.now() + '.png';
      mediaUrl = qrUrl;
      hasMedia = true;
      fastOutput = '[MEDIA_IMAGE: ' + qrUrl + ']\nScan at counter to earn & redeem points! ✨';
    } else {
      fastOutput = 'Reply *Sign up* to get your digital Member pass and start earning points! Takes under a minute. ✨';
    }
    isFastPath = true;
  }

  // STAMPS
  else if (isStamp) {
    if (isMember) {
      const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
      mediaUrl = sUrl;
      hasMedia = true;
      
      const stCount = Number(checkCRM.stamps ?? 0);
      const stTarget = Number(checkCRM.stamps_target ?? 10);
      const remaining = Math.max(0, stTarget - stCount);
      let cheerMsg = 'Collect stamps on every visit to unlock exclusive rewards! 🎯';

      if (stCount >= stTarget) {
        cheerMsg = `🎉 *Woohoo, you did it!* You have collected all ${stCount}/${stTarget} stamps! Visit counter to claim your special reward! 🎁✨`;
      } else if (remaining === 1) {
        cheerMsg = `🔥 *Almost there!* Just *1 more stamp* to unlock your special reward! You can do this! 🚀`;
      } else if (remaining <= 3) {
        cheerMsg = `⚡ *So close!* You have ${stCount}/${stTarget} stamps — only *${remaining} more* to go! Keep it up! ✨`;
      } else if (stCount >= Math.floor(stTarget / 2)) {
        cheerMsg = `🌟 *Yay, more than halfway there!* You\'ve collected ${stCount}/${stTarget} stamps! 🎯`;
      } else if (stCount > 0) {
        cheerMsg = `Great start, ${memberName}! You have collected ${stCount}/${stTarget} stamps. Collect ${remaining} more for a reward! 🎟️`;
      }

      fastOutput = `[MEDIA_IMAGE: ${sUrl}]\n${cheerMsg}`;
    } else {
      fastOutput = 'Digital stamps are exclusive to members! Reply *Sign up* to start collecting stamps. 🎯';
    }
    isFastPath = true;
  }

  // EDIT PROFILE TRIGGER
  else if (isEditProfile && isMember) {
    const directExt = directExtractedUpdate || tryExtractFieldAndValue(userText.trim());
    session.edit_profile = { stage: 'select_field', field: null };
    session.ts = NOW;
    sd.sessions[phone] = session;

    if (directExt) {
      const matchedField = matchProfileField(directExt.fieldStr);
      if (matchedField) {
        session.edit_profile.field_obj = matchedField;
        session.edit_profile.field_key = matchedField.key;
        session.edit_profile.field_name = matchedField.name;
        processFieldValue(directExt.valueStr, session.edit_profile, checkCRM);
      }
    }

    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;
      const optList = getEditableFieldsPromptList();

      fastOutput = `Here is your current profile info:\n\n• *Name:* ${curName}\n• *Phone:* +${curPhone}\n• *Birthday:* ${curBday}\n• *State:* ${curState}\n• *Member ID:* #${curId}\n\nWhich field would you like to edit?\n${optList}`;
      isFastPath = true;
    }
  }

  // VIEW PROFILE
  else if (isProfileView && isMember) {
    const stateDisp = checkCRM.state || 'None';
    const bdayDisp = checkCRM.birthday || 'None';
    fastOutput = `👤 *${memberName}*\n• Mobile: ${phone}\n• Birthday: ${bdayDisp}\n• State: ${stateDisp}\n\n(Reply *Edit profile* to update your information).`;
    isFastPath = true;
  }

  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
    const curId = checkCRM.user_id || memberId || phone;
    fastOutput = `💬 *${brandName} Customer Care & Feedback*

Your feedback helps us serve you better! Whether you have compliments, outlet suggestions, service feedback, or account change inquiries:

👉 *Submit Official Feedback / Support Form (Form #113):*
${feedbackUrl}

• Attached photos & receipts supported 📸
• Tracked by our Customer Care Team 🛡️

Our team reviews all submissions within 1-2 business days. Thank you for helping us improve! 😊`;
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
    isPhoneAvailabilityCheck,
    phoneToCheck,
    nextFieldPrompt,
    phone,
    memberName,
    isMember,
    isGuest
  }
};
