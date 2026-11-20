// Dynamic Guest Classifier v14: Dynamic Outlets & Clean Concierge Tone
const ext = $('Extract Dynamic User').item?.json || $('Extract Dynamic User').first?.()?.json || {};
const userText = String(ext.userText || '').trim();
const phone = ext.senderPhone;
const timeOfDay = ext.timeOfDay || 'day';
const checkMember = $('Check Member In CRM').item?.json || $('Check Member In CRM').first?.()?.json || {};
const crmOutlets = Array.isArray(checkMember.outlets) ? checkMember.outlets : [];
const gatewayBaseUrl = ext.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';
const brandName = checkMember.brand_name || 'Oasis';

const NOW = Date.now();
const sd = $getWorkflowStaticData('global');
sd.guests ??= {};
let session = sd.guests[phone] || {};

const norm = userText.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim();
const words = norm ? norm.split(' ').length : 0;
const padded = ` ${norm} `;
const hasWord = (...kw) => kw.some(k => /[一-鿿]/.test(k) ? norm.includes(k) : padded.includes(` ${k} `));
const short = words <= 6 && userText.length <= 80;

const isGreeting = /^(?:(?:hi+|hello+|hey+|hai+|hye+|yo+|hola|salam|morning|good morning|afternoon|good afternoon|evening|good evening)(?: there)?|你好|哈罗)$/.test(norm);
const isOutlet = short && hasWord('outlet', 'outlets', 'store', 'stores', 'branch', 'branches', 'location', 'locations', 'cawangan', 'kedai', 'nearest', 'terdekat', '分店', '分行', '地址');
const isAllListRequest = hasWord('all', 'whole', 'full', 'list', 'semua', 'semuanya', 'all of them', 'full list', 'whole list');

let fastOutput = null;
let isFastPath = false;

// Format full outlet card
const formatFullOutletList = () => {
  if (crmOutlets.length === 0) {
    return `We don't have any active store locations listed right now. Stay tuned! 😊`;
  }
  const cards = crmOutlets.map((o, idx) => {
    const name = o.outlet_name || `Store #${idx + 1}`;
    const city = o.city ? ` (${o.city})` : '';
    const addr = o.address ? `\n🏠 ${o.address}` : '';
    const tel = o.contact_number ? `\n📞 ${o.contact_number}` : '';
    return `📍 *${name}*${city}${addr}${tel}`;
  }).join('\n\n');
  return `Here is our complete store directory! 🏪\n\n${cards}[MSG_SPLIT]Feel free to visit any branch! Reply *Sign up* anytime to earn rewards when you dine. ✨`;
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

if (session.pending_outlet_query && (isAllListRequest || hasWord('whole', 'all', 'full', 'list'))) {
  delete sd.guests[phone];
  fastOutput = formatFullOutletList();
  isFastPath = true;
} else if (session.pending_outlet_query && words <= 5 && !isGreeting && !hasWord('cancel', 'stop', 'bye')) {
  delete sd.guests[phone];
  const matches = findMatchingOutlets(userText);
  if (matches.length > 0) {
    const list = matches.map(o => `📍 *${o.outlet_name}* (${o.city || 'Malaysia'})\n🏠 ${o.address || ''}\n📞 ${o.contact_number || '-'}`).join('\n\n');
    fastOutput = `Here are the matching branches near *${userText.trim()}*! 📍\n\n${list}[MSG_SPLIT]Reply *Sign up* anytime to unlock member perks when you visit! ✨`;
  } else {
    const cities = [...new Set(crmOutlets.map(o => o.city).filter(Boolean))];
    const cityStr = cities.length > 0 ? cities.join(' and ') : 'our main locations';
    fastOutput = `We don't have a branch in *${userText.trim()}* at the moment! 😊[MSG_SPLIT]Our current branches are in *${cityStr}*. Would you like me to send the *full list*? 🏪`;
  }
  isFastPath = true;
} else if (isGreeting) {
  delete sd.guests[phone];
  const g = timeOfDay === 'morning' ? 'Good morning' : timeOfDay === 'afternoon' ? 'Good afternoon' : 'Good evening';
  fastOutput = `${g}! ✨ Welcome to ${brandName}.[MSG_SPLIT]How can I help you today? Reply *Sign up* anytime to join our rewards club! 😊`;
  isFastPath = true;
} else if (isOutlet) {
  if (isAllListRequest) {
    fastOutput = formatFullOutletList();
    isFastPath = true;
  } else {
    const directMatches = findMatchingOutlets(userText);
    if (directMatches.length > 0) {
      const list = directMatches.map(o => `📍 *${o.outlet_name}* (${o.city || 'Malaysia'})\n🏠 ${o.address || ''}\n📞 ${o.contact_number || '-'}`).join('\n\n');
      fastOutput = `Here are our branch details for your area! 📍\n\n${list}[MSG_SPLIT]Reply *Sign up* anytime to earn rewards on your visit! ✨`;
      isFastPath = true;
    } else {
      const uniqueCities = [...new Set(crmOutlets.map(o => o.city).filter(Boolean))];
      const citiesText = uniqueCities.length > 0 ? ` in *${uniqueCities.join('*, *')}*` : '';
      sd.guests[phone] = { pending_outlet_query: true, ts: NOW };
      fastOutput = `We currently have branches${citiesText}! 🏪[MSG_SPLIT]Would you like to see the *whole list*, or find a branch in a *specific area*? 📍`;
      isFastPath = true;
    }
  }
}

return {
  is_fast_path: isFastPath,
  isFastPath,
  output: fastOutput,
  text: fastOutput,
  phone,
  brand_name: brandName,
  userText
};
