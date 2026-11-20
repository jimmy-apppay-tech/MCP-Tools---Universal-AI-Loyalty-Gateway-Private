(function(){
// Dynamic Customer Identity Extractor & Webhook Deduplicator
const entry = $json.entry?.[0]?.changes?.[0]?.value;
const message = entry?.messages?.[0] || $json.messages?.[0];
const contact = entry?.contacts?.[0] || {};

if (!message || !message.from) {
  return [];
}

const messageId = String(message.id || '');

// Webhook Deduplication: Prevent Meta Cloud API network retries from triggering double replies
const staticData = $getWorkflowStaticData('global');
staticData.seenMessages = staticData.seenMessages || {};
const now = Date.now();

// Clean up expired message IDs older than 2 minutes (120,000ms)
for (const [id, timestamp] of Object.entries(staticData.seenMessages)) {
  if (now - timestamp > 120000) {
    delete staticData.seenMessages[id];
  }
}

// If this exact message ID was already processed in the last 2 minutes, drop it silently!
if (messageId && staticData.seenMessages[messageId]) {
  return [];
}
if (messageId) {
  staticData.seenMessages[messageId] = now;
}

let senderPhone = String(message.from).replace(/\D/g, '');
let senderName = contact.profile?.name || 'Guest';

let userLocation = null;
if (message.type === 'location' && message.location) {
  userLocation = {
    latitude: Number(message.location.latitude),
    longitude: Number(message.location.longitude),
    name: message.location.name || '',
    address: message.location.address || ''
  };
}

let userText = message.text?.body;
if (!userText) {
  if (userLocation) {
    userText = '[Location shared]';
  } else if (message.type === 'interactive') {
    userText = message.interactive?.button_reply?.title || message.interactive?.list_reply?.title || '[Button Clicked]';
  } else if (message.type === 'image') {
    userText = '[Image attached]';
  } else {
    userText = 'Hello';
  }
}

// Compute dynamic time-of-day context (Asia/Kuala_Lumpur GMT+8)
const klTimeStr = new Date().toLocaleString("en-US", { timeZone: "Asia/Kuala_Lumpur", hour12: false });
const currentHour = new Date(klTimeStr).getHours();
const currentMonth = new Date(klTimeStr).getMonth() + 1; // 1-12

let timeOfDay = "day";
let mealContext = "";

if (currentHour >= 5 && currentHour < 12) {
  timeOfDay = "morning";
  mealContext = "breakfast / morning coffee";
} else if (currentHour >= 12 && currentHour < 17) {
  timeOfDay = "afternoon";
  mealContext = "lunch / tea-time treat";
} else if (currentHour >= 17 && currentHour < 22) {
  timeOfDay = "evening";
  mealContext = "dinner";
} else {
  timeOfDay = "night";
  mealContext = "late-night bite";
}

const gatewayBaseUrl = 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com';

return {
  senderPhone,
  senderName,
  gatewayBaseUrl,
  userText: userText.trim(),
  messageId: messageId,
  currentHour,
  currentMonth,
  timeOfDay,
  mealContext,
  userLocation,
  gatewayUrl: `${gatewayBaseUrl}/api/mcp_runner`
};

})