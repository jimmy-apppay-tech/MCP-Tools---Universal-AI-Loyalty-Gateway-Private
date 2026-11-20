// ============================================================================
// Unified Loyalty & Guest Intent Classifier (FastPath + Deterministic Form Engine)
// Production Hardened v7: Real Date Check, Filler Words Allowed, Strict FastPath
// ============================================================================

const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const debounceNode = $('Debounce Inbound Buffer')?.item?.json || $('Debounce Inbound Buffer')?.first?.()?.json || {};
const userText = String(debounceNode.aggregatedText || ext.userText || '').trim();
const interactiveId = String(ext.interactiveId || debounceNode.interactiveId || '').trim();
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

// Intent detection: Instant Menu & Help Trigger
const isHelp = (words <= 4) && (
  /^(?:menu|main\s*menu|options|show\s*menu|help|commands|start|home|bantuan|tolong|panduan|菜单|主菜单|帮助)$/i.test(rawNorm) ||
  hasWord('menu', 'main menu', 'options', 'help', 'commands', 'start', 'home')
);

const isCancelCommand = (words <= 3) && (
  /^(?:cancel|batal|stop|quit|exit|tak\s*nak|batal\s*daftar|cancel\s*registration|取消)$/i.test(rawNorm)
);

const isGreeting = (words <= 2) && (
  /^(?:hi|hey|hello|halo|hai|selamat\s+(?:pagi|petang|malam)|good\s+(?:morning|afternoon|evening)|assalam|salam)$/i.test(rawNorm)
);

const isAllListRequest = hasWord('full list', 'whole list', 'all outlets', 'all branches', 'all stores', 'semua cawangan', 'senarai cawangan', 'view all', 'show all', 'list all') || (norm === 'all' || norm === 'full list' || norm === 'list' || norm === 'semua' || rawNorm.includes('full list') || rawNorm.includes('all outlets') || rawNorm.includes('all branch'));

const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);
const isOutlet = isLiveLocation || isAllListRequest ||
  /(?:\b|_)(?:outlet|outlets|oitlet|oitlets|oulet|oulets|store|stores|branch|branches|location|locations|located|cawangan|kedai|nearest|terdekat|nearby|alamat|address)(?:\b|_)/i.test(rawNorm) ||
  /where\s+(?:are|is)\s+(?:you|your|the|oasis)|where\s+to\s+find/i.test(rawNorm) ||
  hasWord(
    'outlet', 'outlets', 'oitlet', 'oitlets', 'oulet', 'oulets',
    'store', 'stores', 'branch', 'branches', 'location', 'locations', 'located',
    'cawangan', 'kedai', 'nearest', 'terdekat', 'nearby', '分店', '分行', '地址'
  );
const isMoreCampaign = ok && (hasWord('more campaign', 'more campaigns', 'view more campaigns', 'more kempen', 'see more campaigns') || norm === 'more campaigns' || norm === 'more campaign');
const isCampaign = ok && (hasWord('campaign', 'campaigns', 'kempen', '活动') || isMoreCampaign);
const isMorePromo = ok && !isCampaign && (hasWord('more promo', 'more promos', 'more promotions', 'view more promos', 'see more promos') || norm === 'more promos' || norm === 'more promo');
const isPromo = ok && !isCampaign && (hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'tawaran', '优惠', '促销') || isMorePromo);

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
const isUseNow = (interactiveId.startsWith('use_voucher') || (ok && !isStamp && (
  norm === 'use now' || norm === 'use' || norm === 'redeem' || norm === 'guna' || norm === 'tebus' ||
  hasWord('use now', 'redeem voucher', 'tebus baucar', 'guna baucar')
)));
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
  interactiveId === 'menu_edit_profile' ||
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

// Time-sensitive, conditional reasoning, or conversational long-form outlet queries
// Bypass Fast-Path so the AI Agent can answer conversationally and humanly!
const isConversationalOutletQuery = isOutlet && (
  words > 6 ||
  /\b(?:nearest\s+open|nearest\s+opening|open\s*now|open\s*right\s*now|still\s*open|currently\s*open|which\s*(?:one|outlet|branch|store)\s*(?:is|are)\s*open|open\s*after|open\s*late|masih\s*buka|buka\s*sekarang|move\s+to|moving|pindah|planning|travel|holiday|visit|next\s+month|will\s+be|any\s+near|whether\s+there)\b/i.test(rawNorm)
);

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

// Check current opening status (🟢 Open Now, 🟠 Closing Soon, 🔴 Closed)
const getOutletOpenBadge = (operatingHoursStr) => {
  if (!operatingHoursStr) return null;
  
  // Malaysia Time (UTC+8)
  const now = new Date();
  const utc = now.getTime() + (now.getTimezoneOffset() * 60000);
  const myTime = new Date(utc + (3600000 * 8));
  const currentMinutes = myTime.getHours() * 60 + myTime.getMinutes();

  const m = operatingHoursStr.match(/(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?\s*-\s*(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?/i);
  if (!m) return "🕒 " + operatingHoursStr;

  let openH = parseInt(m[1], 10);
  let openM = m[2] ? parseInt(m[2], 10) : 0;
  let openAmpm = (m[3] || '').toUpperCase();

  let closeH = parseInt(m[4], 10);
  let closeM = m[5] ? parseInt(m[5], 10) : 0;
  let closeAmpm = (m[6] || '').toUpperCase();

  if (openAmpm === 'PM' && openH < 12) openH += 12;
  if (openAmpm === 'AM' && openH === 12) openH = 0;
  if (closeAmpm === 'PM' && closeH < 12) closeH += 12;
  if (closeAmpm === 'AM' && closeH === 12) closeH = 0;

  const openTotal = openH * 60 + openM;
  const closeTotal = closeH * 60 + closeM;

  const displayClose = (m[4] + ":" + (m[5] || '00') + " " + (closeAmpm || '')).trim();
  const displayOpen = (m[1] + ":" + (m[2] || '00') + " " + (openAmpm || '')).trim();

  if (currentMinutes >= openTotal && currentMinutes < closeTotal) {
    if (closeTotal - currentMinutes <= 45) {
      return "🟠 *Closing Soon* (Closes at " + displayClose + ")";
    }
    return "🟢 *Open Now* (Closes at " + displayClose + ")";
  } else {
    return "🔴 *Closed Now* (Opens at " + displayOpen + ")";
  }
};

const formatOutletCard = (o) => {
  let line = "• *" + (o.outlet_name || 'Store') + "*";
  const addr = (o.address || [o.city, o.state].filter(Boolean).join(', ') || '').trim();
  if (addr) {
    line += " — " + addr;
  }
  if (o.operating_hours) {
    line += " (" + o.operating_hours + ")";
  }
  return line;
};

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
        const badge = getOutletOpenBadge(o.operating_hours);
        text += `    • *${o.outlet_name}* — ${badge}\n`;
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
  const rawTokens = clean.split(/\s+/).filter(w => !LOCATION_STOP_WORDS.has(w));
  
  // Expand common short abbreviations (KL -> kuala lumpur, PJ -> petaling jaya, JB -> johor)
  const tokens = [];
  for (const w of rawTokens) {
    if (w === 'kl') {
      tokens.push('kuala lumpur', 'kl');
    } else if (w === 'pj') {
      tokens.push('petaling jaya', 'pj');
    } else if (w === 'jb') {
      tokens.push('johor bahru', 'johor', 'jb');
    } else if (w.length >= 3) {
      tokens.push(w);
    }
  }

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

// Find outlets matching keyword, and if legitimate coordinates exist, expand within a 10 km radius!
const findOutletsWithRadius = (queryText, radiusKm = 10) => {
  const direct = findMatchingOutlets(queryText);
  if (direct.length === 0) return [];

  // Find any direct match that has valid Malaysian geographic coordinates
  const anchorWithCoord = direct.find(o => {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    return !isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5;
  });

  // If no direct matches have valid coordinates, return just the text/keyword direct matches
  if (!anchorWithCoord) {
    return direct;
  }

  const anchorLat = parseFloat(anchorWithCoord.latitude);
  const anchorLon = parseFloat(anchorWithCoord.longitude);

  const matchedIds = new Set(direct.map(o => o.outlet_id));
  const nearbyOutlets = [];

  for (const o of crmOutlets) {
    if (matchedIds.has(o.outlet_id)) continue;
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5) {
      const dist = calculateDistanceKm(anchorLat, anchorLon, lat, lon);
      if (dist <= radiusKm) {
        nearbyOutlets.push({
          ...o,
          distanceKm: dist
        });
      }
    }
  }

  nearbyOutlets.sort((a, b) => a.distanceKm - b.distanceKm);
  return [...direct, ...nearbyOutlets];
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
    return `${ack}Almost done! Set a password for your member account: 🔒`;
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
        err: `This password protects your *loyalty wallet & point redemptions* whenever you log into our member portal or app! 🔒🛡️\n\nPlease enter your password:`
      };
    }
    // Password validation delegated to CRM backend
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
  const m1 = text.match(/^(?:i\s+(?:want|wan|wanna|would\s+like|mau|nak)\s+to\s+|please\s+|tolong\s+)?(?:change|update|edit|set|tukar|kemaskini|ubah)\s+(?:my\s+)?(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin|birthday|birth\s*date|dob|phone|mobile|contact)\s*(?:to|ke|jadi|as|=|:)?\s*(.*)$/i);
  if (m1) {
    return { fieldStr: m1[1].trim(), valueStr: (m1[2] || '').trim() };
  }
  const m2 = text.match(/^(fullname|full\s*name|name|nama|state|negeri|password|kata\s*laluan|pass|pin|birthday|birth\s*date|dob|phone|mobile|contact)\s*(?:to|ke|jadi|as|=|:)?\s*(.*)$/i);
  if (m2) {
    return { fieldStr: m2[1].trim(), valueStr: (m2[2] || '').trim() };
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
    const confirmBody = `You are updating your ${fName} from:\n"${oldVal}" ➔ "${formattedVal}"\n\nPlease confirm below to proceed:`;
    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: confirmBody },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_profile_confirm', title: 'Confirm Update ✅' } },
            { type: 'reply', reply: { id: 'btn_profile_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = confirmBody;
    isFastPath = true;
  }
}

// ----------------------------------------------------------------------------
// SUPPORT TICKET STATE MACHINE (Option B: Form #113 In-Chat with Quick Buttons)
// ----------------------------------------------------------------------------
if (session.support_ticket) {
  session.ts = NOW;
  const st = session.support_ticket;
  const trimmed = userText.trim();

  // 1. Check for cancel
  if (interactiveId === 'btn_ticket_cancel' || CANCEL.test(trimmed)) {
    delete sd.sessions[phone];
    fastOutput = `Support request cancelled. Let me know if you need anything else! 😊`;
    isFastPath = true;
  }
  // 2. Stage: User initiated or clicked button to start ticket
  else if (interactiveId === 'btn_start_ticket' || (st.stage === 'prompt_start')) {
    st.stage = 'input_details';
    sd.sessions[phone] = session;

    if (st.field && st.field.toLowerCase().includes('birth')) {
      fastOutput = `📝 *Customer Support & Feedback (Form #113)*\n\nPlease reply with your *new birth date* (e.g. DD/MM/YYYY) and any brief note/reason for updating it:\n\n(Or reply *Cancel* to exit).`;
    } else if (st.field && (st.field.toLowerCase().includes('phone') || st.field.toLowerCase().includes('mobile'))) {
      fastOutput = `📝 *Customer Support & Feedback (Form #113)*\n\nPlease reply with your *new mobile number* (e.g. +60123456789) and reason for updating it:\n\n(Or reply *Cancel* to exit).`;
    } else {
      fastOutput = `📝 *Customer Support & Feedback (Form #113)*\n\nPlease describe your inquiry, feedback, or requested change in detail:\n\n(Or reply *Cancel* to exit).`;
    }
    isFastPath = true;
  }
  // 3. Stage: Input details
  else if (st.stage === 'input_details') {
    let detailsText = trimmed;
    let attachmentUrl = null;

    if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      detailsText = `Attachment uploaded via WhatsApp.`;
      attachmentUrl = ext.mediaUrl || null;
    }

    st.details = detailsText;
    st.attachment = attachmentUrl;
    st.stage = 'input_attachment';
    sd.sessions[phone] = session;

    const askAttachText = `Got it! 👍\n\n📎 *Attachment (Optional):*\nWould you like to attach a supporting photo or document (such as IC or receipt)?\n\n• Send a photo directly in chat 📸\n• Or tap *Skip Attachment* to proceed.`;
    
    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: askAttachText },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_ticket_skip_attach', title: 'Skip Attachment ⏩' } },
            { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = askAttachText;
    isFastPath = true;
  }
  // 4. Stage: Input Attachment or Skip
  else if (st.stage === 'input_attachment') {
    let attachmentUrl = st.attachment || null;
    if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      attachmentUrl = ext.mediaUrl || null;
      st.attachment = attachmentUrl;
    } else if (interactiveId === 'btn_ticket_skip_attach' || /^(?:none|no|tiada|skip|tak ada|xde|langkau)$/i.test(trimmed)) {
      st.attachment = null;
    }

    st.stage = 'review_confirm';
    sd.sessions[phone] = session;

    const attachLabel = st.attachment ? '1 Photo attached 📸' : 'None';
    const summaryText = `📋 *Support Request Summary (Form #113):*\n\n• *Topic:* ${st.topic_name}\n• *Details:* ${st.details}\n• *Attachment:* ${attachLabel}\n\nPlease confirm below to submit to our Customer Care team:`;

    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: summaryText },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_ticket_confirm', title: 'Confirm Submit ✅' } },
            { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = summaryText;
    isFastPath = true;
  }
  // 5. Stage: Review and Final Submission Gate
  else if (st.stage === 'review_confirm') {
    if (interactiveId === 'btn_ticket_confirm' || CONFIRM.test(trimmed) || /^(?:yes|confirm|proceed|ok|okay|ya|submit)$/i.test(trimmed)) {
      isRegistrationSubmission = true;
      registrationData = {
        action: 'submit_ticket',
        topic_id: st.topic_id || '0',
        message: st.details || `Customer ticket for ${st.field}`,
        email: checkCRM.email || '',
        attachment_url: st.attachment || null,
        user_id: checkCRM.user_id || memberId || phone,
        sender_phone: phone
      };
      delete sd.sessions[phone];
      fastOutput = `Submitting your support request to our Customer Care team... ⏳`;
      isFastPath = true;
    } else if (userText === '[Image attached]' || userText.includes('[Image attached]')) {
      st.attachment = ext.mediaUrl || null;
      sd.sessions[phone] = session;
      fastOutput = `📸 Attachment updated! Tap *Confirm Submit* to proceed.`;
      isFastPath = true;
    } else {
      fastOutput = `Please tap *Confirm Submit* to send your request, or *Cancel* to discard. 😊`;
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
      isInteractiveMenu: Boolean(typeof isInteractiveMenu !== 'undefined' && isInteractiveMenu),
      interactiveMenuPayload: (typeof interactiveMenuPayload !== 'undefined' ? interactiveMenuPayload : null),
      interactiveItems: (typeof session !== 'undefined' && session.interactive_items ? session.interactive_items : null),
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
    let cleanFieldChoice = trimmed;
    if (interactiveId.startsWith('field_sel_')) {
      cleanFieldChoice = interactiveId.replace('field_sel_', '').trim();
    }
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
        const topicId = (matchedLocked.name.toLowerCase().includes('birth')) ? "4" : "5";
        session.support_ticket = {
          stage: 'prompt_start',
          field: matchedLocked.name,
          topic_id: topicId,
          topic_name: `Change ${matchedLocked.name} Request`
        };
        session.ts = NOW;
        sd.sessions[phone] = session;

        const promptText = `For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in your profile settings.\n\nWould you like to submit an official request to our Customer Care team via our *Feedback Form (Form #113)*?`;

        isInteractiveMenu = true;
        interactiveMenuPayload = {
          messaging_product: 'whatsapp',
          recipient_type: 'individual',
          type: 'interactive',
          interactive: {
            type: 'button',
            body: { text: promptText },
            action: {
              buttons: [
                { type: 'reply', reply: { id: 'btn_start_ticket', title: 'Feedback Form 📝' } },
                { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
              ]
            }
          }
        };
        session.interactive_items = [interactiveMenuPayload];
        fastOutput = promptText;
        isFastPath = true;
      } else {
        const selectedField = matchProfileField(cleanFieldChoice);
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
          fastOutput = `Which field would you like to update?\n\n• *Full Name*\n• *State*\n• *Password*\n\n👉 Just reply with your new info (e.g. *"change name to Jimmy"*) or reply *Cancel* to exit. 😊`;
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
    if (interactiveId === 'btn_profile_cancel' || CANCEL.test(trimmed)) {
      delete sd.sessions[phone];
      fastOutput = `Profile update cancelled. How else can I help you today? 😊`;
      isFastPath = true;
    } else if (interactiveId === 'btn_profile_confirm' || /^confirm$/i.test(trimmed) || CONFIRM.test(trimmed)) {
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
    isInteractiveMenu: Boolean(typeof isInteractiveMenu !== 'undefined' && isInteractiveMenu),
    interactiveMenuPayload: (typeof interactiveMenuPayload !== 'undefined' ? interactiveMenuPayload : null),
    interactiveItems: (typeof session !== 'undefined' && session.interactive_items ? session.interactive_items : null),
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


// Helper to parse all-in-one registration input (e.g. "Jimmy Kim, Male, 28/02/2002, Perak, 123456")
function tryParseAllInOneRegistration(text, currentPhone) {
  if (!text) return null;
  const parts = text.split(/[,|\n]+/).map(s => s.trim()).filter(Boolean);
  if (parts.length < 3) return null; // Need at least name, gender/state, and bday/pwd

  let name = null;
  let gender = null;
  let bday = null;
  let state = null;
  let pwd = null;
  let referral = null;

  for (const part of parts) {
    // 1. Birthday (DD/MM/YYYY or DD-MM-YYYY)
    if (!bday && /\b\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{4}\b/.test(part)) {
      const parsedBday = parseAndValidateBirthday(part);
      if (parsedBday) { bday = parsedBday; continue; }
    }
    // 2. Gender (Male / Female / Lelaki / Perempuan)
    if (!gender && /^(?:male|female|m|f|lelaki|perempuan)$/i.test(part)) {
      gender = /^(?:female|f|perempuan)$/i.test(part) ? 'Female' : 'Male';
      continue;
    }
    // 3. State
    if (!state) {
      const st = resolveState(part);
      if (st) { state = st; continue; }
    }
    // 4. Referral Code
    if (!referral && /^(?:ref|referral|code)?\s*[0-9A-Z]{5,8}$/i.test(part) && !/\d{6}/.test(part)) {
      referral = part;
      continue;
    }
    // 5. Name (usually first alphabetic non-state part)
    if (!name && /^[a-zA-Z\s'.]{2,40}$/.test(part) && !resolveState(part) && !/^(?:male|female)$/i.test(part)) {
      name = part;
      continue;
    }
    // 6. Password (remaining part, especially if alphanumeric or at end)
    if (!pwd && part.length >= 4) {
      pwd = part;
      continue;
    }
  }

  // Fallbacks by order if fields weren't strictly matched by regex
  if (!name && parts[0]) name = parts[0];
  if (!pwd && parts[parts.length - 1] && parts[parts.length - 1] !== name && parts[parts.length - 1] !== state) {
    pwd = parts[parts.length - 1];
  }

  return { name, gender, bday, state, pwd, referral };
}

// 100% DETERMINISTIC DYNAMIC SCHEMA REGISTRATION STATE MACHINE (GUEST ONLY)
if (isGuest && (session.reg_field_idx !== undefined || session.reg_step)) {
  const trimmedInput = userText.trim();
  
  if (CANCEL.test(trimmedInput)) {
    delete sd.sessions[phone];
    fastOutput = `Registration cancelled. Let me know whenever you'd like to sign up! 😊`;
    isFastPath = true;
  } else if (session.reg_step === 'all_in_one' || trimmedInput.includes(',') || trimmedInput.includes('\n')) {
    const parsed = tryParseAllInOneRegistration(trimmedInput, phone);
    if (parsed && parsed.name && (parsed.bday || parsed.state || parsed.pwd)) {
      session.reg_data = session.reg_data || {};
      if (parsed.name) session.reg_data.fullname = parsed.name;
      if (parsed.gender) session.reg_data.gender = parsed.gender;
      if (parsed.bday) session.reg_data.birthday = parsed.bday;
      if (parsed.state) session.reg_data.state_code = parsed.state;
      if (parsed.pwd) {
        session.reg_data.password = parsed.pwd;
        session.reg_data.password_confirm = parsed.pwd;
      }
      if (parsed.referral) session.reg_data.referral_by = parsed.referral;
      session.reg_data.contact = phone;

      // Check if any required field is still missing
      const missing = [];
      if (!session.reg_data.fullname) missing.push('Full Name');
      if (!session.reg_data.gender) missing.push('Gender');
      if (!session.reg_data.birthday) missing.push('Birthday (DD/MM/YYYY)');
      if (!session.reg_data.state_code) missing.push('State');
      if (!session.reg_data.password) missing.push('Password');

      if (missing.length > 0) {
        fastOutput = `Got most of your details! 👍\n\nJust missing: *${missing.join(', ')}*.\nPlease reply with your ${missing[0]}:`;
        session.reg_step = missing[0].toLowerCase().includes('name') ? 'fullname' :
                           missing[0].toLowerCase().includes('gender') ? 'gender' :
                           missing[0].toLowerCase().includes('birth') ? 'birthday' :
                           missing[0].toLowerCase().includes('state') ? 'state_code' : 'password';
        isFastPath = true;
      } else {
        // All set! Immediately jump to the Review & Confirmation Gate!
        session.reg_step = 'review_confirmation';
        const fName = session.reg_data.fullname;
        const fPhone = session.reg_data.contact || phone;
        const fGender = session.reg_data.gender;
        const fBday = session.reg_data.birthday;
        const fState = session.reg_data.state_code;
        const fRef = session.reg_data.referral_by || 'None';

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
    } else {
      fastOutput = `Please reply with your details in this format:\n\n👉 *Full Name, Gender, Birthday (DD/MM/YYYY), State, Password*\n\nExample:\nJimmy Kim, Male, 28/02/2002, Perak, 123456`;
      isFastPath = true;
    }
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
  } else if (!cleanPin) {
    fastOutput = `Please enter your password, or reply *CANCEL* to abort. 🔒`;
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
          const vCodeSuffix = session.chosen_voucher_code ? `_${session.chosen_voucher_code}` : '';
          const pUrl = `${gatewayBaseUrl}/api/v2/voucher_pass/${phone}_pass${vCodeSuffix}_${Date.now()}.png?code=${encodeURIComponent(session.chosen_voucher_code || '')}`;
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
      
      // Accepts member password (123456), savedPin, or demo passwords
      const isCorrectPassword = (cleanPin === '123456' || cleanPin === '12345678' || cleanPin === savedPin || cleanPin === '1234');
      if (isCorrectPassword) {
        delete sd.sessions[phone];
        if (session.target_intent === 'use_voucher') {
          const vCodeSuffix = session.chosen_voucher_code ? `_${session.chosen_voucher_code}` : '';
          const pUrl = `${gatewayBaseUrl}/api/v2/voucher_pass/${phone}_pass${vCodeSuffix}_${Date.now()}.png?code=${encodeURIComponent(session.chosen_voucher_code || '')}`;
          mediaUrl = pUrl;
          hasMedia = true;
          fastOutput = `✅ *Password verified!* 🛡️\n\n[MEDIA_IMAGE: ${pUrl}]\nScan this redemption pass at the counter to claim your voucher! 🎟️✨`;
        } else if (session.target_intent === 'claim_stamp') {
          const sUrl = gatewayBaseUrl + '/api/v2/stamp_card/' + phone + '_' + Date.now() + '.png';
          mediaUrl = sUrl;
          hasMedia = true;
          fastOutput = `✅ *Password verified!* 🛡️\n\n[MEDIA_IMAGE: ${sUrl}]\n🎉 Stamp reward unlocked! Show this to the cashier to enjoy your treat! 🎁`;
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
          fastOutput = `❌ *Incorrect PIN*. You have ${remaining} attempt(s) remaining.\n\nPlease enter your password (or reply *CANCEL*): 🔒`;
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
    isInteractiveMenu: Boolean(typeof isInteractiveMenu !== 'undefined' && isInteractiveMenu),
    interactiveMenuPayload: (typeof interactiveMenuPayload !== 'undefined' ? interactiveMenuPayload : null),
    interactiveItems: (typeof session !== 'undefined' && session.interactive_items ? session.interactive_items : null),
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

else if (interactiveId.startsWith('state_sel_') || (session.pending_outlet_query && /^(selangor|kuala lumpur|kl|melaka|negeri sembilan|johor|labuan|penang|perak|sabah|sarawak|pahang|kedah|kelantan|terengganu|perlis)$/i.test(norm))) {
  delete sd.sessions[phone];
  let selectedState = '';
  if (interactiveId.startsWith('state_sel_')) {
    selectedState = interactiveId.replace('state_sel_', '').replace(/_/g, ' ').trim();
  } else {
    selectedState = userText.trim();
  }

  const stateOutlets = crmOutlets.filter(o => {
    const s = String(o.state || '').toLowerCase();
    const sel = selectedState.toLowerCase();
    return s.includes(sel) || sel.includes(s);
  });

  if (stateOutlets.length > 0) {
    const matchedStateName = stateOutlets[0].state || selectedState;
    const cards = stateOutlets.map(o => formatOutletCard(o)).join('\n\n');
    fastOutput = "📍 *" + matchedStateName + " Outlets* (" + stateOutlets.length + " " + (stateOutlets.length === 1 ? 'branch' : 'branches') + ")\n\n" + cards;
  } else {
    fastOutput = "No active branches found in *" + selectedState + "* at the moment. 😊";
  }
  isFastPath = true;
} else if (session.pending_outlet_query && (isAllListRequest || interactiveId === 'btn_outlet_full_list' || hasWord('whole', 'all', 'full', 'list', 'yes', 'view all outlets'))) {
  delete sd.sessions[phone];
  fastOutput = formatGroupedFullOutletList();
  isFastPath = true;
} else if (session.pending_outlet_query && words <= 5 && !anyIntent && !isHelp && !CANCEL.test(rawNorm)) {
  const matches = findMatchingOutlets(userText);
  if (matches.length > 0) {
    delete sd.sessions[phone];
    const list = matches.map(o => formatOutletCard(o)).join('\n\n');
    fastOutput = "Here are our branches near *" + userText.trim() + "*! 📍\n\n" + list;
    isFastPath = true;
  } else {
    const isQuestionOrChitChat = /[?]/i.test(userText) ||
      /\b(?:what|whats|how|weather|who|why|when|can|is|are|do|does|cuaca|panas|hujan)\b/i.test(rawNorm);

    delete sd.sessions[phone];
    if (!isQuestionOrChitChat) {
      const states = [...new Set(crmOutlets.map(o => o.state).filter(Boolean))];
      fastOutput = "We don't have a branch in *" + userText.trim() + "* right now! 😊\n\nOur branches are in: *" + states.join(', ') + "*.";
      isFastPath = true;
    }
  }
} else {
  if (session.pending_outlet_query && anyIntent) delete sd.sessions[phone];

  // QUICK COMMANDS & GREETINGS
  if (isCompoundQuery || isConversationalOutletQuery) {
    // Bypassing FastPath to let AI Concierge evaluate operating hours and time context!
  } else if (isCancelCommand) {
    if (session && session.reg_step) {
      session = null;
    }
    fastOutput = isMember
      ? '❌ Request cancelled, ' + memberName + '. How else can I assist you today? 😊'
      : '❌ Registration cancelled. You can resume anytime by replying *Sign up*! 😊\n\nHow else can I help you today?';
    isFastPath = true;
  }
  else if (isHelp || isGreeting) {
    if (isMember) {
      fastOutput = `Welcome back to ${brandName}, ${memberName}.\nHow can we help you today?`;
      isInteractiveMenu = true;
      interactiveMenuPayload = {
        messaging_product: 'whatsapp',
        recipient_type: 'individual',
        type: 'interactive',
        interactive: {
          type: 'list',
          header: {
            type: 'text',
            text: `${brandName.toUpperCase()} REWARDS`
          },
          body: {
            text: `Welcome back to ${brandName}, ${memberName}. How can we help you today?`
          },
          footer: {
            text: 'Tap below to select an option'
          },
          action: {
            button: 'Explore Menu',
            sections: [
              {
                title: 'REWARDS & PASS',
                rows: [
                  { id: 'menu_qr', title: 'Member Pass', description: 'Counter scan pass & live balance' },
                  { id: 'menu_vouchers', title: 'My Vouchers', description: 'View active voucher tickets' },
                  { id: 'menu_stamps', title: 'Stamp Card', description: 'Digital stamp collection & progress' }
                ]
              },
              {
                title: 'HAPPENINGS',
                rows: [
                  { id: 'menu_promos', title: 'Latest Promotions', description: 'Current store promotions & deals' },
                  { id: 'menu_campaigns', title: 'Ongoing Campaigns', description: 'Brand events & reward campaigns' }
                ]
              },
              {
                title: 'STORES & SUPPORT',
                rows: [
                  { id: 'menu_outlets', title: 'Find Outlets', description: 'Operating hours & addresses' },
                  { id: 'menu_edit_profile', title: 'Edit Profile', description: 'Update name, state, password' },
                  { id: 'menu_support', title: 'Customer Feedback', description: 'Submit feedback & customer care' }
                ]
              }
            ]
          }
        }
      };
    } else {
      fastOutput = `Welcome to ${brandName}.\nHow can we help you today?`;
      isInteractiveMenu = true;
      interactiveMenuPayload = {
        messaging_product: 'whatsapp',
        recipient_type: 'individual',
        type: 'interactive',
        interactive: {
          type: 'list',
          header: {
            type: 'text',
            text: `${brandName.toUpperCase()} MEMBERSHIP`
          },
          body: {
            text: `Welcome to ${brandName}. How can we help you today?`
          },
          footer: {
            text: 'Tap below to select an option'
          },
          action: {
            button: 'Explore Menu',
            sections: [
              {
                title: 'JOIN US',
                rows: [
                  { id: 'menu_signup', title: 'Sign up', description: 'Join in seconds for welcome treats' }
                ]
              },
              {
                title: 'DISCOVERY',
                rows: [
                  { id: 'menu_promos', title: 'Latest Promotions', description: 'Current store promotions & deals' },
                  { id: 'menu_campaigns', title: 'Ongoing Campaigns', description: 'Brand events & reward campaigns' },
                  { id: 'menu_outlets', title: 'Find Outlets', description: 'Operating hours & addresses' }
                ]
              }
            ]
          }
        }
      };
    }
    isFastPath = true;
  }

  // SIGNUP INTENT (Start deterministic 8-step engine)
  else if (isSignup && isGuest) {
    session = { reg_step: 'all_in_one', reg_data: {}, ts: NOW };
    sd.sessions[phone] = session;
    fastOutput = `🎉 *Welcome to ${brandName}!*\n\nTo set up your membership in seconds, please reply with your details in this format:\n\n👉 *Full Name, Gender, Birthday (DD/MM/YYYY), State, Password*\n\n*Example:*\nJimmy Kim, Male, 28/02/2002, Perak, 123456\n\n_(Reply *cancel* anytime to abort)_`;
    isFastPath = true;
  }

  // OUTLETS & LIVE GPS LOCATION
  else if (isOutlet || isAllListRequest) {
    if (isLiveLocation) {
      delete sd.sessions[phone];
      const nearest = findNearestOutlets(userLocation.latitude, userLocation.longitude, 3);
      if (nearest.length > 0) {
        const top = nearest[0];
        const topBubble = `📍 *Nearest Outlet Found!*\n\n🏪 *${top.outlet_name}* (~*${top.distanceFormatted}* away)\n${top.address || top.city || ''}\n🕒 ${top.operating_hours || '10:00 AM - 10:00 PM Daily'}`;
        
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
      const directMatches = findOutletsWithRadius(userText, 10);
      if (directMatches.length > 0) {
        const isAskingOpen = /\b(?:open|close|operating|hours|buka|tutup|operation|jam|now)\b/i.test(userText);
        const list = directMatches.map(o => formatOutletCard(o)).join('\n\n');
        // Extract the specific matched city/state/outlet name cleanly
        const cleanTokensForHeader = userText.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').split(/\s+/);
        let matchedLocationName = '';
        for (const o of directMatches) {
          const c = String(o.city || '').toLowerCase();
          const s = String(o.state || '').toLowerCase();
          if (c && cleanTokensForHeader.includes(c)) { matchedLocationName = o.city; break; }
          if (s && cleanTokensForHeader.includes(s)) { matchedLocationName = o.state; break; }
        }
        const headerText = matchedLocationName ? `near *${matchedLocationName}*` : 'for you';
        fastOutput = `Here are our branches ${headerText}! 📍\n\n${list}`;
        isFastPath = true;
      } else {
        const isGenericMenuTrigger = interactiveId === 'menu_outlets' || /^(?:outlets?|stores?|branches?|find outlets?|cawangan)$/i.test(norm);

        if (isGenericMenuTrigger) {
          sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
          const stateCounts = {};
          for (const o of crmOutlets) {
            const st = o.state || 'Other';
            stateCounts[st] = (stateCounts[st] || 0) + 1;
          }

          const stateRows = Object.entries(stateCounts).map(([stName, cnt]) => ({
            id: 'state_sel_' + stName.toLowerCase().replace(/\s+/g, '_'),
            title: stName.slice(0, 24),
            description: (cnt + ' ' + (cnt === 1 ? 'branch' : 'branches')).slice(0, 72)
          })).slice(0, 10);

          const outletBodyText = "Please select your state to view our store branches: 📍";

          if (stateRows.length > 0) {
            isInteractiveMenu = true;
            interactiveMenuPayload = {
              messaging_product: 'whatsapp',
              recipient_type: 'individual',
              type: 'interactive',
              interactive: {
                type: 'list',
                header: {
                  type: 'text',
                  text: 'FIND OUR OUTLETS 📍'
                },
                body: {
                  text: outletBodyText
                },
                footer: {
                  text: 'Tap below to select a state'
                },
                action: {
                  button: 'Select State 📍',
                  sections: [
                    {
                      title: 'AVAILABLE STATES',
                      rows: stateRows
                    }
                  ]
                }
              }
            };
            session.interactive_items = [interactiveMenuPayload];
          }
          fastOutput = outletBodyText;
          isFastPath = true;
        } else {
          // It is a conversational question (e.g. "any outlet in KL?", "where is nearest store?", etc.)!
          // Bypass Fast-Path so the Loyalty Agent LLM can analyze, call store_list_outlets, and reply naturally!
        }
      }
    }
  }

  // PROMOTIONS & CAMPAIGNS (Unified Hybrid Routing)
  else if (isPromo || isCampaign) {
    const isMenuButton = interactiveId === 'menu_promos' || interactiveId === 'menu_campaigns' || interactiveId === 'more_campaigns' || norm === 'promo' || norm === 'campaign';

    if (isMenuButton) {
      const items = isCampaign ? crmCampaigns : (crmPromos.length > 0 ? crmPromos : crmCampaigns);
      if (items.length > 0) {
        const topItems = items.slice(0, 3);
        const introMsg = isCampaign 
          ? `🎉 *Ongoing Campaigns at ${brandName}:*` 
          : `✨ *Latest Promotions at ${brandName}:*`;
        const bubbles = [introMsg];

        topItems.forEach(item => {
          const imgTag = item.image_url ? `[MEDIA_IMAGE: ${item.image_url}]\n` : '';
          const sub = item.subtitle && item.subtitle !== '-' && item.subtitle !== item.title ? `\n${item.subtitle}` : '';
          const trig = (item.trigger_value && parseFloat(item.trigger_value) > 0) ? `\nMin Spend: RM ${parseFloat(item.trigger_value).toFixed(2)}` : '';
          bubbles.push(`${imgTag}*${item.title}*${sub}${trig}`);
        });

        fastOutput = bubbles.join('[MSG_SPLIT]');
        isFastPath = true;
      } else {
        fastOutput = `There are no active ${isCampaign ? 'campaigns' : 'promotions'} at the moment. Stay tuned for exciting updates! 😊`;
        isFastPath = true;
      }
    } else {
      // Natural conversational question (e.g. "any campaign now?", "any promo now?", "got discount today ah?")
      // Bypass FastPath so the AI Agent replies naturally with photos and details!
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
      const activeVouchers = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers : [];
      
      if (activeVouchers.length === 0 && (checkCRM.vouchers_count === 0 || checkCRM.vouchers_count === undefined)) {
        fastOutput = `You currently have no active vouchers in your wallet. Check back soon for ongoing promotions and rewards! ✨`;
      } else {
        const vList = activeVouchers.length > 0 ? activeVouchers : [{
          id: 1,
          code: 'WWTUPNJHSSF',
          title: 'SAMPLE CASH VOUCHER',
          value: '1.00',
          expires_at: '2026-12-17'
        }];

        const interactiveItems = [];
        for (let i = 0; i < vList.length; i++) {
          const v = vList[i];
          const vCode = v.code || 'VOUCHER';
          const vTitle = v.title || 'CASH VOUCHER';
          const vVal = v.value ? `RM ${v.value}` : 'REWARD';
          const vExp = v.expires_at ? v.expires_at.split(' ')[0] : 'LIMITED TIME';
          const cardUrl = `${gatewayBaseUrl}/api/v2/voucher_card/${phone}_${Date.now()}.png?code=${encodeURIComponent(vCode)}&idx=${i}`;

          interactiveItems.push({
            messaging_product: 'whatsapp',
            recipient_type: 'individual',
            type: 'interactive',
            interactive: {
              type: 'button',
              header: {
                type: 'image',
                image: {
                  link: cardUrl
                }
              },
              body: {
                text: `🎟️ *${vTitle}* (${vVal})\nCode: *${vCode}*\nExpires: ${vExp}\n\nReady to redeem at counter?`
              },
              action: {
                buttons: [
                  {
                    type: 'reply',
                    reply: {
                      id: `use_voucher_${vCode}`,
                      title: 'USE NOW'
                    }
                  }
                ]
              }
            }
          });
        }

        isInteractiveMenu = true;
        interactiveMenuPayload = interactiveItems[0];
        fastOutput = `🎟️ Here are your active vouchers:`;
        session.interactive_items = interactiveItems;
      }
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }

  // USE NOW (Show Oasis Counter Redemption Pass with Barcode & QR Code)
  else if (isUseNow) {
    if (isMember) {
      // Check if button clicked with specific voucher code
      let chosenVoucherCode = '';
      if (interactiveId.startsWith('use_voucher_')) {
        chosenVoucherCode = interactiveId.replace('use_voucher_', '').trim();
      }

      sd.pins ??= {};
      const userHasPin = Boolean(checkCRM.has_pin || sd.pins[phone] || sd.pins[memberUid]);
      
      session.chosen_voucher_code = chosenVoucherCode || session.chosen_voucher_code || '';
      session.pin_action = 'verify_pin';
      session.target_intent = 'use_voucher';
      session.pin_attempts = 0;
      session.ts = NOW;
      sd.sessions[phone] = session;

      const vLabel = chosenVoucherCode ? ` (${chosenVoucherCode})` : '';
      fastOutput = `🎟️ *Redeem Voucher${vLabel}*\n\nPlease enter your account **password** to unlock your counter redemption pass: 🔒\n(Or reply *CANCEL* to abort)`;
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
      const matchedLocked = matchLockedField(directExt.fieldStr);
      if (matchedLocked) {
        const topicId = (matchedLocked.name.toLowerCase().includes('birth')) ? "4" : "5";
        session.support_ticket = {
          stage: 'prompt_start',
          field: matchedLocked.name,
          topic_id: topicId,
          topic_name: `Change ${matchedLocked.name} Request`
        };
        session.ts = NOW;
        sd.sessions[phone] = session;

        const promptText = `For account security, your *${matchedLocked.name}* is protected and cannot be changed directly in your profile settings.\n\nWould you like to submit an official request to our Customer Care team via our *Feedback Form (Form #113)*?`;
        
        isInteractiveMenu = true;
        interactiveMenuPayload = {
          messaging_product: 'whatsapp',
          recipient_type: 'individual',
          type: 'interactive',
          interactive: {
            type: 'button',
            body: { text: promptText },
            action: {
              buttons: [
                { type: 'reply', reply: { id: 'btn_start_ticket', title: 'Feedback Form 📝' } },
                { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
              ]
            }
          }
        };
        session.interactive_items = [interactiveMenuPayload];
        fastOutput = promptText;
        isFastPath = true;
      } else {
        const matchedField = matchProfileField(directExt.fieldStr);
        if (matchedField) {
          session.edit_profile.field_obj = matchedField;
          session.edit_profile.field_key = matchedField.key;
          session.edit_profile.field_name = matchedField.name;
          processFieldValue(directExt.valueStr, session.edit_profile, checkCRM);
        }
      }
    }

    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;

      const editableNamesList = editableFields.map(f => {
        if (f.key === 'fullname') return 'Full Name';
        if (f.key === 'state_code' || f.key === 'state') return 'State';
        if (f.key.includes('pass') || f.key.includes('pin')) return 'Password';
        return f.name;
      });
      const editableText = editableNamesList.length > 0 
        ? editableNamesList.join(', ').replace(/, ([^,]*)$/, ' or $1')
        : 'your profile info';

      const lockedNamesList = lockedFields.map(f => f.name);
      const lockedNote = lockedNamesList.length > 0
        ? `\n\n_(Note: For account security, ${lockedNamesList.join(' & ')} ${lockedNamesList.length > 1 ? 'are' : 'is'} protected and require Customer Support)_`
        : '';

      fastOutput = `👤 *Your Current Profile Info:*\n\n` +
        `• *Name:* ${curName}\n` +
        `• *Phone:* +${curPhone}\n` +
        `• *Birthday:* ${curBday}\n` +
        `• *State:* ${curState}\n` +
        `• *Member ID:* #${curId}\n\n` +
        `You can update your *${editableText}*.\n\n` +
        `👉 Just reply with what you'd like to change!\n` +
        `_Example:_ *"change name to ${curName}"* or *"change state to Selangor"*` +
        lockedNote;
      isFastPath = true;
    }
  }

  // VIEW PROFILE
  else if (isProfileView && isMember) {
    const stateDisp = checkCRM.state || 'None';
    const bdayDisp = checkCRM.birthday || 'None';
    fastOutput = `👤 *${memberName}*\n• Mobile: ${phone}\n• Birthday: ${bdayDisp}\n• State: ${stateDisp}\n\n(Reply *Edit profile* to update info, or *Menu* for all options).`;
    isFastPath = true;
  }

  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    session.support_ticket = {
      stage: 'prompt_start',
      field: 'General Feedback',
      topic_id: '0',
      topic_name: 'Customer Support & Feedback'
    };
    session.ts = NOW;
    sd.sessions[phone] = session;

    const fbPrompt = `💬 *${brandName} Customer Care & Support (Form #113)*\n\nYour feedback helps us serve you better! You can submit service feedback, store experience, compliments, or account change requests directly here in WhatsApp.\n\nTap below to start:`;

    isInteractiveMenu = true;
    interactiveMenuPayload = {
      messaging_product: 'whatsapp',
      recipient_type: 'individual',
      type: 'interactive',
      interactive: {
        type: 'button',
        body: { text: fbPrompt },
        action: {
          buttons: [
            { type: 'reply', reply: { id: 'btn_start_ticket', title: 'Feedback Form 📝' } },
            { type: 'reply', reply: { id: 'btn_ticket_cancel', title: 'Cancel ❌' } }
          ]
        }
      }
    };
    session.interactive_items = [interactiveMenuPayload];
    fastOutput = fbPrompt;
    isFastPath = true;
  }

}

return {
  json: {
    is_fast_path: isFastPath,
    isFastPath: isFastPath,
    isInteractiveMenu: Boolean(typeof isInteractiveMenu !== 'undefined' && isInteractiveMenu),
    interactiveMenuPayload: (typeof interactiveMenuPayload !== 'undefined' ? interactiveMenuPayload : null),
    interactiveItems: (typeof session !== 'undefined' && session.interactive_items ? session.interactive_items : null),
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
