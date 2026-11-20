import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

with open('live_n8n_classifier_actual.js', 'r', encoding='utf-8') as src:
    text = src.read()

# 1. Update formatOutletCard using raw string escaping
idx1 = text.find('const formatOutletCard = (o) => {')
idx1_end = text.find('};', idx1) + 2

new_card_code = '''const formatOutletCard = (o) => {
  let card = "📍 *" + (o.outlet_name || 'Store') + "*";
  if (o.operating_hours) {
    const badge = getOutletOpenBadge(o.operating_hours);
    if (badge) card += "\\n" + badge;
  }
  if (o.address) {
    card += "\\n🏠 " + o.address;
  } else if (o.city || o.state) {
    card += "\\n🏠 " + [o.city, o.state].filter(Boolean).join(', ');
  }
  if (o.contact_number) {
    card += "\\n📞 " + o.contact_number;
  }
  if (o.google_maps_url) {
    card += "\\n🗺️ " + o.google_maps_url;
  }
  return card;
};'''

text = text[:idx1] + new_card_code + text[idx1_end:]

# 2. Update pending_outlet_query
idx2 = text.find("else if (session.pending_outlet_query && (isAllListRequest || interactiveId === 'btn_outlet_full_list'")
idx2_end = text.find('// QUICK COMMANDS & GREETINGS', idx2)

new_pending_code = '''else if (interactiveId.startsWith('state_sel_') || (session.pending_outlet_query && /^(selangor|kuala lumpur|kl|melaka|negeri sembilan|johor|labuan|penang|perak|sabah|sarawak|pahang|kedah|kelantan|terengganu|perlis)$/i.test(norm))) {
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
    const cards = stateOutlets.map(o => formatOutletCard(o)).join('\\n\\n');
    fastOutput = "📍 *" + matchedStateName + " Outlets* (" + stateOutlets.length + " " + (stateOutlets.length === 1 ? 'branch' : 'branches') + ")\\n\\n" + cards;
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
    const list = matches.map(o => formatOutletCard(o)).join('\\n\\n');
    fastOutput = "Here are our branches near *" + userText.trim() + "*! 📍\\n\\n" + list;
    isFastPath = true;
  } else {
    const isQuestionOrChitChat = /[?]/i.test(userText) ||
      /\\b(?:what|whats|how|weather|who|why|when|can|is|are|do|does|cuaca|panas|hujan)\\b/i.test(rawNorm);

    delete sd.sessions[phone];
    if (!isQuestionOrChitChat) {
      const states = [...new Set(crmOutlets.map(o => o.state).filter(Boolean))];
      fastOutput = "We don't have a branch in *" + userText.trim() + "* right now! 😊\\n\\nOur branches are in: *" + states.join(', ') + "*.";
      isFastPath = true;
    }
  }
} else {
  if (session.pending_outlet_query && anyIntent) delete sd.sessions[phone];

  '''

text = text[:idx2] + new_pending_code + text[idx2_end:]

# 3. Update OUTLETS initial prompt with Interactive List
idx3 = text.find('// OUTLETS & LIVE GPS LOCATION')
idx3_sub = text.find('sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };', idx3)
idx3_end = text.find('// PROMOTIONS (Conversational intro + photo cards)', idx3_sub)

new_outlet_sub = '''sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
        const stateCounts = {};
        for (const o of crmOutlets) {
          const st = o.state || 'Other';
          stateCounts[st] = (stateCounts[st] || 0) + 1;
        }

        const stateRows = Object.entries(stateCounts).map(([stName, cnt]) => ({
          id: 'state_sel_' + stName.toLowerCase().replace(/\\s+/g, '_'),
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
      }
    }
  }

  '''

text = text[:idx3_sub] + new_outlet_sub + text[idx3_end:]

with open('live_n8n_classifier_safe.js', 'w', encoding='utf-8') as f:
    f.write(text)

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        n['parameters']['jsCode'] = text

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put(url, headers=headers, json=payload)
print('Deploy status:', res.status_code)
