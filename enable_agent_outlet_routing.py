import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        code = n['parameters']['jsCode']
        break

# Target the else block inside isOutlet where no direct matches were found
idx_target = code.find('sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };')
idx_end = code.find('// PROMOTIONS (Conversational intro + photo cards)', idx_target)

# Check if the query is a button tap or generic "outlets/stores" inquiry vs a conversational question
# If it's a conversational question that didn't match a simple keyword, let it fall through to the Loyalty Agent!
new_fallback = '''const isGenericMenuTrigger = interactiveId === 'menu_outlets' || /^(?:outlets?|stores?|branches?|find outlets?|cawangan)$/i.test(norm);

        if (isGenericMenuTrigger) {
          sd.sessions[phone] = { pending_outlet_query: true, ts: NOW };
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
        } else {
          // It is a conversational question (e.g. "any outlet in KL?", "where is nearest store?", etc.)!
          // Bypass Fast-Path so the Loyalty Agent LLM can analyze, call store_list_outlets, and reply naturally!
        }
      }
    }
  }

  '''

code = code[:idx_target] + new_fallback + code[idx_end:]

# Update Loyalty Agent prompt to use Option B formatting
for n in wf['nodes']:
    if n['name'] == 'Loyalty Agent':
        sm = n['parameters']['options']['systemMessage']
        old_outlet_prompt = '''# OUTLETS:
- Outlets are 100% dynamic from CRM. Never invent or hardcode locations.
- If customer asks about store locations, call `Loyalty MCP Tool` with tool_name='lookup_outlets'.
- If the customer asks for a location and no branch is in that specific city, inform them politely and list the actual cities available.'''

        new_outlet_prompt = '''# OUTLETS & STORE INQUIRIES:
- Outlets are 100% dynamic from CRM. Never invent or hardcode locations.
- If customer asks about store locations, call `Loyalty MCP Tool` with tool_name='lookup_outlets' and pass the city/state in tool_args={'state_or_city': '<location>'}.
- Format each matching branch as a clean bullet using Option B format:
  `• *[Outlet Name]* — [Address] ([Business Hours])`
  (Do NOT generate or include Google Maps URLs; only include operating hours if returned in the CRM data).
- If no branch matches the requested location, politely let them know and list the active states/cities available in CRM.'''

        if old_outlet_prompt in sm:
            n['parameters']['options']['systemMessage'] = sm.replace(old_outlet_prompt, new_outlet_prompt)
            print('Updated Loyalty Agent systemMessage with Option B instructions!')

for n in wf['nodes']:
    if n['name'] == 'Unified Intent & Registration Classifier':
        n['parameters']['jsCode'] = code

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put(url, headers=headers, json=payload)
print('Updated n8n workflow with hybrid conversational routing, status:', res.status_code)
