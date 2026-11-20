// Instant Intent Classifier v14: 100% Dynamic Outlets with Smart Clarification & Universal CRM Editability Guard
const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const userText = String(ext.userText || '').trim();
const phone = ext.senderPhone;
const timeOfDay = ext.timeOfDay || 'day';
const memberData = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const NOW = Date.now();
const TTL = 180000; // pending confirmations/questions expire after 3 minutes

// Dynamic CRM Form Profile Fields & Editability (Universal across any CRM)
const profileFields = Array.isArray(memberData.profile_fields) ? memberData.profile_fields : [];
const lockedFields = Array.isArray(memberData.profile_locked_fields) ? memberData.profile_locked_fields : [];

const isFieldLocked = (fieldKey) => {
  if (lockedFields.includes(fieldKey)) return true;
  const match = profileFields.find(f => f.key === fieldKey || f.name?.toLowerCase() === fieldKey.toLowerCase());
  return match ? !match.is_editable : false;
};

const getFieldLabel = (fieldKey, fallback) => {
  const match = profileFields.find(f => f.key === fieldKey || f.name?.toLowerCase() === fieldKey.toLowerCase());
  return match?.name || fallback;
};

// Short-lived per-member session state
const sd = $getWorkflowStaticData('global');
sd.sessions ??= {};
for (const [k, s] of Object.entries(sd.sessions)) if (NOW - (s.ts || 0) > 600000) delete sd.sessions[k];
let session = sd.sessions[phone] || {};
if (session.ts && NOW - session.ts > TTL) { delete sd.sessions[phone]; session = {}; }

// Malaysian states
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

// Member & brand data
const brandName = memberData.brand_name || 'Oasis';
const memberName = memberData.member_name || 'Member';
const memberId = memberData.user_id || memberData.id || phone;
const nameSlug = String(memberName).trim().replace(/[^\p{L}\p{N}]+/gu, '_');
const points = memberData.point_balance ?? 0;
const cashRebate = memberData.cash_rebate_value || 'RM 0.00';
const vouchersCount = memberData.vouchers_count ?? 0;
const birthday = memberData.birthday || 'None';
const stateDisp = showState(memberData.state);
const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const crmOutlets = Array.isArray(memberData.outlets) ? memberData.outlets : [];

// Normalisation
const norm = userText.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim();
const words = norm ? norm.split(' ').length : 0;
const padded = ` ${norm} `;
const hasWord = (...kw) => kw.some(k => /[一-鿿]/.test(k) ? norm.includes(k) : padded.includes(` ${k} `));
const short = words <= 6 && userText.length <= 80;
const BLOCK = ['pay', 'how', 'why', 'redeem', 'earn', 'apply', 'lost', 'replace', 'expire', 'expiry', 'use', 'terms', 'tnc', 'buy', 'not', 'cannot', 'problem', 'error'];
const ok = short && !hasWord(...BLOCK);

// Intents
const isStamp = ok && hasWord('stamp', 'stamps', 'cop', 'setem', '印章', '集点卡');
const isQR = ok && !isStamp && hasWord('qr', 'pass', 'card', 'barcode', 'scan', 'kad', '二维码', '会员卡');
const isVoucher = ok && !isStamp && !isQR && hasWord('voucher', 'vouchers', 'kupon', 'baucar', 'coupon', 'coupons', '优惠券', '卡券');
const isBalance = ok && !isStamp && !isQR && !isVoucher && hasWord('point', 'points', 'balance', 'rebate', 'baki', 'mata', '积分', '余额');

const isOutlet = ok && hasWord('outlet', 'outlets', 'store', 'stores', 'branch', 'branches', 'location', 'locations', 'cawangan', 'kedai', 'nearest', 'terdekat', '分店', '分行', '地址');
const isAllListRequest = hasWord('all', 'whole', 'full', 'list', 'semua', 'semuanya', 'all of them', 'full list', 'whole list');

const isCampaign = ok && hasWord('campaign', 'campaigns', 'kempen', '活动');
const isPromo = ok && !isCampaign && hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'tawaran', '优惠', '促销');

const isGreeting = /^(?:(?:hi+|hello+|hey+|hai+|hye+|yo+|hola|salam|morning|good morning|afternoon|good afternoon|evening|good evening)(?: there)?|你好|哈罗)$/.test(norm);
const isProfileView = /^(?:(?:show|view|check|see|tunjuk|edit|update)\s+)?(?:me\s+)?(?:my\s+)?(?:profile|profil|maklumat)$/i.test(userText.trim()) ||
                      /(?:want to edit my profile|edit profile|update my profile|show my profile)/i.test(userText.trim());

const askName = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:name|nama)$/i.test(norm);
const askState = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:state|negeri)$/i.test(norm);
const askBday = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:birthday|dob|tarikh\s*lahir)$/i.test(norm);
const askContact = /^(?:can\s+(?:i\s+)?)?(?:change|update|tukar)\s+(?:my\s+)?(?:phone|mobile|contact|nombor|telefon)$/i.test(norm);

// Dynamic Change Command Regexes
const nameRx = /(?:(?:change|update|tukar|set|ganti)\s+(?:my\s+)?(?:name|nama)\s+(?:to|ke|=)\s*|^(?:my\s+)?(?:new\s+)?(?:name|nama)\s*[:=]\s*)(.{2,60})$/i;
const stateRx = /(?:(?:change|update|tukar|set|ganti)\s+(?:my\s+)?(?:state|negeri|region)\s+(?:to|ke|=)\s*|^(?:my\s+)?(?:state|negeri|region)\s*[:=]\s*)(.{2,40})$/i;
const bdayRx = /(?:(?:change|update|tukar|set|ganti)\s+(?:my\s+)?(?:birthday|dob|tarikh\s*lahir)\s+(?:to|ke|=)\s*|^(?:my\s+)?(?:birthday|dob|tarikh\s*lahir)\s*[:=]\s*)(.{6,20})$/i;
const contactRx = /(?:(?:change|update|tukar|set|ganti)\s+(?:my\s+)?(?:phone|mobile|contact|nombor|telefon)\s+(?:to|ke|=)\s*|^(?:my\s+)?(?:new\s+)?(?:phone|mobile|contact)\s*[:=]\s*)(.{8,20})$/i;

const isChangeCommand = nameRx.test(userText) || stateRx.test(userText) || bdayRx.test(userText) || contactRx.test(userText);
const anyIntent = isStamp || isQR || isVoucher || isBalance || isOutlet || isCampaign || isPromo || isGreeting || isProfileView || askName || askState || askBday || askContact || isChangeCommand;

const CONFIRM = /^(?:confirm|yes|y|ya|yep|yup|betul|ok|okay|proceed|setuju|是|好|确认)$/i;
const CANCEL = /^(?:no|n|nope|cancel|batal|tak|taknak|abort|不|不要|取消)$/i;
const STOP = /^(?:thanks|thank you|tq|terima kasih|hi|hello|ok|okay|nvm|never mind|bye)$/i;

const clean = s => String(s).replace(/\s+(?:please|pls|plz|thanks|thank you|tq|ya|lah)\s*$/i, '').replace(/[.!?\s]+$/, '').trim();
const NAME_OK = /^\p{L}[\p{L}\s'.\-@]{1,39}$/u;
const parseName = v => {
  v = clean(v).replace(/\s+/g, ' ');
  return NAME_OK.test(v) && v.split(' ').length <= 6 ? v : null;
};
const parseState = v => {
  const code = STATES[clean(v).toLowerCase().replace(/\s+/g, ' ')];
  return code ? { code, name: CODE_TO_NAME[code] } : null;
};
const parseBirthday = v => {
  v = clean(v);
  let y, m, d, mt;
  if ((mt = v.match(/^(\d{4})[-\/.](\d{1,2})[-\/.](\d{1,2})$/))) { y = +mt[1]; m = +mt[2]; d = +mt[3]; }
  else if ((mt = v.match(/^(\d{1,2})[-\/.](\d{1,2})[-\/.](\d{4})$/))) { d = +mt[1]; m = +mt[2]; y = +mt[3]; }
  else return null;
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) return null;
  if (y < 1920 || dt.getTime() > NOW) return null;
  return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
};

let fastOutput = null, isFastPath = false;
let mediaUrl = null, hasMedia = false;
let isProfileUpdate = false, updatedField = null;
let newFullname = null, newState = null, newStateDisplay = null, newBirthday = null;

// Dynamic Profile Instructions builder
const buildDynamicProfileInstructions = () => {
  const options = [];
  if (!isFieldLocked('fullname')) options.push('• *Change name to [New Name]*');
  if (!isFieldLocked('state_code')) options.push('• *Change state to [State]*');
  if (!isFieldLocked('birthday')) options.push('• *Change birthday to [YYYY-MM-DD]*');
  
  if (options.length === 0) {
    return `Your profile details are currently managed by store administration. Contact support if you need updates! 😊`;
  }
  return `Which detail would you like to update? Just reply like:\n${options.join('\n')}[MSG_SPLIT]I'll ask you to confirm before saving! ✏️`;
};

const profileCard = () => `👤 *Your Profile:*\n• Full Name: ${memberName}\n• Mobile: ${phone}\n• Birthday: ${birthday}\n• State / Region: ${stateDisp}`;

const confirmPrompt = (label, shown, payload) => {
  sd.sessions[phone] = { pending_confirm: { label, ...payload }, ts: NOW };
  fastOutput = `Please confirm, ${memberName}: change your *${label}* to *${shown}*?[MSG_SPLIT]Reply *CONFIRM* to proceed or *CANCEL* to abort. ✏️`;
  isFastPath = true;
};

const lockedFieldResponse = (fieldName) => {
  return `Sorry, ${memberName} — *${fieldName}* is a locked detail in our system and cannot be changed online. 🔒[MSG_SPLIT]Please contact our support team if you need to update it! 😊`;
};

// Format full outlet card
const formatFullOutletList = () => {
  if (crmOutlets.length === 0) {
    return `We don't have any active store locations listed right now, ${memberName}. Stay tuned! 😊`;
  }
  const cards = crmOutlets.map((o, idx) => {
    const name = o.outlet_name || `Store #${idx + 1}`;
    const city = o.city ? ` (${o.city})` : '';
    const addr = o.address ? `\n🏠 ${o.address}` : '';
    const tel = o.contact_number ? `\n📞 ${o.contact_number}` : '';
    return `📍 *${name}*${city}${addr}${tel}`;
  }).join('\n\n');
  return `Here is our complete store directory, ${memberName}! 🏪\n\n${cards}[MSG_SPLIT]Feel free to visit any branch to earn or redeem points! ✨`;
};

// Dynamic search for specific outlet by city / area / name
const findMatchingOutlets = (queryText) => {
  const cleanQ = queryText.toLowerCase().replace(/^(?:i(?:'m|\s+am|\s+now|\s+currently)?\s+(?:at|in|near)\s+)/i, '').trim();
  if (!cleanQ || cleanQ.length < 2) return [];
  return crmOutlets.filter(o => {
    const c = String(o.city || '').toLowerCase();
    const a = String(o.address || '').toLowerCase();
    const s = String(o.state || '').toLowerCase();
    const n = String(o.outlet_name || '').toLowerCase();
    return (c && (cleanQ.includes(c) || c.includes(cleanQ))) ||
           (n && (cleanQ.includes(n) || n.includes(cleanQ))) ||
           (a && cleanQ.split(' ').some(w => w.length >= 4 && a.includes(w)));
  });
};

const pc = session.pending_confirm;

// 1. User replies to active confirmation prompt
if (pc && CONFIRM.test(userText.trim())) {
  isProfileUpdate = true;
  updatedField = pc.label;
  newFullname = pc.fullname ?? null;
  newState = pc.state ?? null;
  newStateDisplay = pc.stateDisplay ?? null;
  newBirthday = pc.birthday ?? null;
  delete sd.sessions[phone];
} else if ((pc || session.pending_field || session.pending_outlet_query) && CANCEL.test(userText.trim())) {
  delete sd.sessions[phone];
  fastOutput = `No problem, ${memberName} — nothing was changed. 😊`;
  isFastPath = true;
} else if (session.pending_outlet_query && (isAllListRequest || hasWord('whole', 'all', 'full', 'list'))) {
  delete sd.sessions[phone];
  fastOutput = formatFullOutletList();
  isFastPath = true;
} else if (session.pending_outlet_query && words <= 5 && !anyIntent && !STOP.test(norm)) {
  delete sd.sessions[phone];
  const matches = findMatchingOutlets(userText);
  if (matches.length > 0) {
    const list = matches.map(o => `📍 *${o.outlet_name}* (${o.city || 'Malaysia'})\n🏠 ${o.address || ''}\n📞 ${o.contact_number || '-'}`).join('\n\n');
    fastOutput = `Here are the matching branches near *${userText.trim()}*, ${memberName}! 📍\n\n${list}[MSG_SPLIT]Feel free to drop by anytime to earn and redeem your points! ✨`;
  } else {
    // Collect available cities dynamically from CRM
    const cities = [...new Set(crmOutlets.map(o => o.city).filter(Boolean))];
    const cityStr = cities.length > 0 ? cities.join(' and ') : 'our main locations';
    fastOutput = `We don't have a branch in *${userText.trim()}* at the moment, ${memberName}! 😊[MSG_SPLIT]Our current branches are in *${cityStr}*. Would you like me to send the *full list*? 🏪`;
  }
  isFastPath = true;
} else {
  if (pc) delete sd.sessions[phone];
  if (session.pending_outlet_query && (isOutlet || isGreeting || isBalance || isVoucher || isQR)) delete sd.sessions[phone];

  let cand = null;
  const mName = userText.match(nameRx);
  const mState = userText.match(stateRx);
  const mBday = userText.match(bdayRx);
  const mContact = userText.match(contactRx);

  if (mName) cand = { field: 'name', key: 'fullname', raw: mName[1] };
  else if (mState) cand = { field: 'state', key: 'state_code', raw: mState[1] };
  else if (mBday) cand = { field: 'birthday', key: 'birthday', raw: mBday[1] };
  else if (mContact) cand = { field: 'contact', key: 'contact', raw: mContact[1] };
  else if (session.pending_field && !anyIntent && !userText.includes('?') && words <= 5 && !STOP.test(norm)) {
    const pk = session.pending_field === 'name' ? 'fullname' : session.pending_field === 'state' ? 'state_code' : session.pending_field;
    cand = { field: session.pending_field, key: pk, raw: userText };
  }

  // Check if candidate modification targets a locked field
  if (cand && isFieldLocked(cand.key)) {
    delete sd.sessions[phone];
    const fieldName = getFieldLabel(cand.key, cand.field === 'birthday' ? 'Birthday' : cand.field === 'contact' ? 'Phone Number' : cand.field);
    fastOutput = lockedFieldResponse(fieldName);
    isFastPath = true;
  } else if (cand) {
    const retry = () => { sd.sessions[phone] = { pending_field: cand.field, ts: NOW }; isFastPath = true; };
    if (cand.field === 'name') {
      const v = parseName(cand.raw);
      if (v) confirmPrompt(getFieldLabel('fullname', 'Name'), v, { fullname: v });
      else { fastOutput = `Sorry, I couldn't read that as a name. Please reply like: *Change name to Ahmad Ali* (letters only).`; retry(); }
    } else if (cand.field === 'state') {
      const s = parseState(cand.raw);
      if (s) confirmPrompt(getFieldLabel('state_code', 'State / Region'), s.name, { state: usesCodes ? s.code : s.name, stateDisplay: s.name });
      else { fastOutput = `I couldn't match that to a state. Please send one of: Johor, Kedah, Melaka, Perak, Penang, Selangor, Kuala Lumpur, etc.`; retry(); }
    } else if (cand.field === 'birthday') {
      const b = parseBirthday(cand.raw);
      if (b) confirmPrompt(getFieldLabel('birthday', 'Birthday'), b, { birthday: b });
      else { fastOutput = `Please send a valid birthday like *1998-05-12* (YYYY-MM-DD or DD/MM/YYYY).`; retry(); }
    }
  } else {
    if (session.pending_field && (anyIntent || STOP.test(norm))) delete sd.sessions[phone];

    // GREETING
    if (isGreeting) {
      const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
      fastOutput = `${g}, ${memberName}! ✨ Welcome back to ${brandName}.[MSG_SPLIT]How can I help you today? 😊`;
      isFastPath = true;
    }

    // POINTS & BALANCE
    else if (isBalance) {
      fastOutput = `You currently have *${points} points* (worth *${cashRebate}* instant rebate), ${memberName}! ✨[MSG_SPLIT]Would you like me to pull up your *QR pass* to scan? 😊`;
      isFastPath = true;
    }

    // VOUCHERS
    else if (isVoucher) {
      if (vouchersCount === 0) {
        fastOutput = `You have no active vouchers right now, ${memberName}. Earn points with your visits to unlock rewards! ✨`;
      } else {
        fastOutput = `You have *${vouchersCount} active voucher(s)* ready in your wallet, ${memberName}! 🎟️[MSG_SPLIT]Would you like me to show your voucher details or your QR pass to redeem? 😊`;
      }
      isFastPath = true;
    }

    // QR / DIGITAL PASS (Dynamic by MemberID + NameSlug with Instant Cache)
    else if (isQR) {
      mediaUrl = `${gatewayBaseUrl}/api/v2/member_qr/${memberId}_${nameSlug}.png`;
      hasMedia = true;
      fastOutput = `[MEDIA_IMAGE: ${mediaUrl}]\n👤 *${memberName}*\n• Mobile: ${phone}\n• State: ${stateDisp}\n\nScan this at the counter to earn points! ✨`;
      isFastPath = true;
    }

    // STAMP CARD (Dynamic by MemberID + NameSlug with Instant Cache)
    else if (isStamp) {
      mediaUrl = `${gatewayBaseUrl}/api/v2/stamp_card/${memberId}_${nameSlug}.png`;
      hasMedia = true;
      fastOutput = `[MEDIA_IMAGE: ${mediaUrl}]\nHere is your live Stamp Card, ${memberName}! 🎁 Collect stamps with each visit to unlock gifts.`;
      isFastPath = true;
    }

    // OUTLETS DIRECTORY & SMART CLARIFICATION (100% DYNAMIC FROM CRM)
    else if (isOutlet) {
      // Check if user specifically asked for full list right away
      if (isAllListRequest) {
        fastOutput = formatFullOutletList();
        isFastPath = true;
      } else {
        // Check if user already provided a specific city/area in this prompt (e.g. "outlet in city")
        const directMatches = findMatchingOutlets(userText);
        if (directMatches.length > 0) {
          const list = directMatches.map(o => `📍 *${o.outlet_name}* (${o.city || 'Malaysia'})\n🏠 ${o.address || ''}\n📞 ${o.contact_number || '-'}`).join('\n\n');
          fastOutput = `Here are our branch details for your area, ${memberName}! 📍\n\n${list}[MSG_SPLIT]Feel free to drop by anytime to earn and redeem your points! ✨`;
          isFastPath = true;
        } else {
          // Dynamic city summary from live CRM outlets
          const uniqueCities = [...new Set(crmOutlets.map(o => o.city).filter(Boolean))];
          const citiesText = uniqueCities.length > 0 ? ` in *${uniqueCities.join('*, *')}*` : '';
          sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
          fastOutput = `We currently have branches${citiesText}! 🏪[MSG_SPLIT]Would you like to see the *whole list*, or find a branch in a *specific area*? 📍`;
          isFastPath = true;
        }
      }
    }

    // MONTHLY PROMOTIONS
    else if (isPromo) {
      const promos = memberData.promotions || [];
      if (promos.length > 0) {
        const list = promos.map(p => `🎁 *${p.title}*${p.description && p.description !== '-' ? ' — ' + p.description : ''}`).join('\n');
        const firstImg = promos.find(p => p.image_url)?.image_url;
        const imgTag = firstImg ? `[MEDIA_IMAGE: ${firstImg}]\n` : '';
        fastOutput = `${imgTag}Here are our latest monthly promotions, ${memberName}! 🎁\n\n${list}[MSG_SPLIT]Feel free to ask if you'd like more details on any deal! 😊`;
        isFastPath = true;
      } else {
        fastOutput = `There are no new promotions listed at the moment, ${memberName}. Stay tuned as new offers drop regularly! 😊`;
        isFastPath = true;
      }
    }

    // ONGOING CAMPAIGNS
    else if (isCampaign) {
      const camps = memberData.campaigns || [];
      if (camps.length > 0) {
        const list = camps.map(c => `🎯 *${c.title}*${c.trigger_value ? ' — Trigger: ' + c.trigger_value : ''}`).join('\n');
        const firstImg = camps.find(c => c.image_url)?.image_url;
        const imgTag = firstImg ? `[MEDIA_IMAGE: ${firstImg}]\n` : '';
        fastOutput = `${imgTag}Here are our ongoing campaigns, ${memberName}! 🌟\n\n${list}[MSG_SPLIT]Ask me anything about how to join or qualify for rewards! 🎯`;
        isFastPath = true;
      } else {
        fastOutput = `There are no active campaigns running at the moment, ${memberName}. Check back soon for exciting challenges! ✨`;
        isFastPath = true;
      }
    }

    // PROFILE VIEW & EDIT INTENT (WITH DYNAMIC EDITABILITY GUARD)
    else if (askContact) {
      if (isFieldLocked('contact')) {
        fastOutput = lockedFieldResponse(getFieldLabel('contact', 'Phone Number'));
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_field: 'contact', ts: NOW };
        fastOutput = `Sure, ${memberName}![MSG_SPLIT]What is your new phone number? 📱`;
        isFastPath = true;
      }
    } else if (askBday) {
      if (isFieldLocked('birthday')) {
        fastOutput = lockedFieldResponse(getFieldLabel('birthday', 'Birthday'));
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_field: 'birthday', ts: NOW };
        fastOutput = `Sure, ${memberName}![MSG_SPLIT]What is your birthday? (YYYY-MM-DD or DD/MM/YYYY) 🎂`;
        isFastPath = true;
      }
    } else if (askName) {
      if (isFieldLocked('fullname')) {
        fastOutput = lockedFieldResponse(getFieldLabel('fullname', 'Name'));
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_field: 'name', ts: NOW };
        fastOutput = `Sure thing, ${memberName}! 😊[MSG_SPLIT]What would you like your name changed to? ✏️`;
        isFastPath = true;
      }
    } else if (askState) {
      if (isFieldLocked('state_code')) {
        fastOutput = lockedFieldResponse(getFieldLabel('state_code', 'State'));
        isFastPath = true;
      } else {
        sd.sessions[phone] = { pending_field: 'state', ts: NOW };
        fastOutput = `Sure, ${memberName}![MSG_SPLIT]Which state or region should I update your profile to? (e.g. Perak, Selangor, Johor, Penang) 📍`;
        isFastPath = true;
      }
    } else if (isProfileView) {
      fastOutput = `Sure, ${memberName}! Here's your current profile:\n\n${profileCard()}[MSG_SPLIT]${buildDynamicProfileInstructions()}`;
      isFastPath = true;
    }
  }
}

return {
  is_fast_path: isFastPath,
  isFastPath,
  is_profile_update: isProfileUpdate,
  updated_field: updatedField,
  new_fullname: newFullname,
  newState,
  new_state: newState,
  new_state_display: newStateDisplay,
  newBirthday,
  new_birthday: newBirthday,
  output: fastOutput,
  text: fastOutput,
  phone,
  member_name: memberName,
  point_balance: points,
  cash_rebate_value: cashRebate,
  vouchers_count: vouchersCount,
  birthday,
  state: memberData.state,
  state_display: stateDisp,
  brand_name: brandName,
  userText,
  media_url: mediaUrl,
  has_media: hasMedia
};
