const sqlite3 = require('/usr/local/lib/node_modules/n8n/node_modules/sqlite3');
const db = new sqlite3.Database('/home/node/.n8n/database.sqlite');

db.all('SELECT nodes, connections FROM workflow_entity WHERE id = ?;', ['mqYc0GC6cw0i2l5U'], (err, rows) => {
  if (err) return console.error(err);
  let nodes = JSON.parse(rows[0].nodes);

  // Filter out 'Check Member Status' and 'Is Guest?' and 'Guest AI Agent (WhatsApp)'
  nodes = nodes.filter(n => n.name !== 'Check Member Status' && n.name !== 'Is Guest?' && n.name !== 'Guest AI Agent (WhatsApp)');

  const agentNode = nodes.find(n => n.name.includes('AI Agent'));
  if (agentNode) {
    agentNode.name = 'Universal Loyalty AI Agent';
    agentNode.parameters.text = "={{ $json.entry?.[0]?.changes?.[0]?.value?.messages?.[0]?.text?.body || $json.messages?.[0]?.text?.body || $json.body || $json.message?.text || 'Hi' }}";
    agentNode.parameters.options = {
      systemMessage: [
        "You are the Oasis Universal Loyalty Concierge on WhatsApp / Telegram.",
        "Customer identifier: {{ $json.entry?.[0]?.changes?.[0]?.value?.messages?.[0]?.from || $json.messages?.[0]?.from || $json.from || $json.message?.from?.id || '601130516004' }}",
        "",
        "# CAPABILITIES VIA 'Custom HTTP Tool (Alternative)':",
        "1. Check if member is registered: manage_member_account with action='check_availability', user_id='<phone>'",
        "2. Check balance/points/wallet cash: get_member_profile with user_id='<phone_or_crm_id>'",
        "3. Register new guest: manage_member_account with action='register', contact='<phone>', name='<name>'",
        "4. Outlets & opening hours: lookup_outlets",
        "5. Offers & promos: explore_offers_and_faq",
        "6. Vouchers: list_available_vouchers",
        "7. Past transactions: get_member_history",
        "",
        "# RULES:",
        "- If customer is not a member yet, politely answer their questions and invite them to register.",
        "- Format with clean WhatsApp Markdown (*bold*, bullet points)."
      ].join('\n')
    };
  }

  const toolNode = nodes.find(n => n.name === 'Custom HTTP Tool (Alternative)');
  if (toolNode) {
    toolNode.parameters.url = 'http://192.168.65.254:8000/api/mcp_runner';
    toolNode.parameters.sendQuery = true;
    toolNode.parameters.parametersQuery = {
      values: [
        {
          name: 'tool',
          value: "={{ $fromAI('tool_name', 'Tool name to call (manage_member_account, get_member_profile, lookup_outlets, explore_offers_and_faq, list_available_vouchers, get_member_history)') }}"
        },
        {
          name: 'args',
          value: "={{ $fromAI('tool_args', 'JSON formatted arguments for the tool, e.g. {\"user_id\": \"11410\"}') }}"
        }
      ]
    };
  }

  const newConnections = {
    'Filter Delivery Receipts': {
      main: [[{ node: 'Universal Loyalty AI Agent', type: 'main', index: 0 }]]
    },
    'Universal Loyalty AI Agent': {
      main: [[{ node: 'Send a text message', type: 'main', index: 0 }]]
    },
    'OpenAI Chat Model': {
      ai_languageModel: [[{ node: 'Universal Loyalty AI Agent', type: 'ai_languageModel', index: 0 }]]
    },
    'Window Buffer Memory': {
      ai_memory: [[{ node: 'Universal Loyalty AI Agent', type: 'ai_memory', index: 0 }]]
    },
    'Custom HTTP Tool (Alternative)': {
      ai_tool: [[{ node: 'Universal Loyalty AI Agent', type: 'ai_tool', index: 0 }]]
    },
    'Telegram Trigger': {
      main: [[{ node: 'Filter Delivery Receipts', type: 'main', index: 0 }]]
    }
  };

  db.run('UPDATE workflow_entity SET nodes = ?, connections = ? WHERE id = ?;', [JSON.stringify(nodes), JSON.stringify(newConnections), 'mqYc0GC6cw0i2l5U'], function(err2) {
    if (err2) console.error('Error updating:', err2);
    else console.log('WORKFLOW_SIMPLIFIED_SUCCESSFULLY');
  });
});
