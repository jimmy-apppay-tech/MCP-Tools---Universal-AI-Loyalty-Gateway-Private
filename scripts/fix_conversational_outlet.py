import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# 1. Update isTimeSensitiveOutletQuery to also catch conversational / long-form outlet queries (words > 6)
# If a user writes a long sentence like "i will move to puchong next months, i want to know whether there is a outlet there or not"
# Pass to the AI Agent so it gives a warm, intelligent conversational answer instead of an awkward robotic template!
old_query_guard = """// Time-sensitive & conditional reasoning outlet queries (e.g. 'nearest opening outlet', 'open right now', 'still open')
// Bypass Fast-Path so the AI Agent can cross-check current time with operating hours!
const isTimeSensitiveOutletQuery = isOutlet && (
  /\\b(?:nearest\\s+open|nearest\\s+opening|open\\s*now|open\\s*right\\s*now|still\\s*open|currently\\s*open|which\\s*(?:one|outlet|branch|store)\\s*(?:is|are)\\s*open|open\\s*after|open\\s*late|masih\\s*buka|buka\\s*sekarang)\\b/i.test(rawNorm)
);"""

new_query_guard = """// Time-sensitive, conditional reasoning, or conversational long-form outlet queries
// Bypass Fast-Path so the AI Agent can answer conversationally and humanly!
const isConversationalOutletQuery = isOutlet && (
  words > 6 ||
  /\\b(?:nearest\\s+open|nearest\\s+opening|open\\s*now|open\\s*right\\s*now|still\\s*open|currently\\s*open|which\\s*(?:one|outlet|branch|store)\\s*(?:is|are)\\s*open|open\\s*after|open\\s*late|masih\\s*buka|buka\\s*sekarang|move\\s+to|moving|pindah|planning|travel|holiday|visit|next\\s+month|will\\s+be|any\\s+near|whether\\s+there)\\b/i.test(rawNorm)
);"""

js = js.replace(old_query_guard, new_query_guard)
js = js.replace("isTimeSensitiveOutletQuery", "isConversationalOutletQuery")

# 2. Extract clean matched place name instead of echoing the entire 20-word sentence in header
old_direct_header = """        const list = directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        fastOutput = `Here are our branches matching *${userText.trim()}*! 📍\\n\\n${list}`;"""

new_direct_header = """        const list = directMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        // Extract the specific matched city/state/outlet name cleanly
        const cleanTokensForHeader = userText.toLowerCase().replace(/[^\\p{L}\\p{N}\\s]/gu, ' ').split(/\\s+/);
        let matchedLocationName = '';
        for (const o of directMatches) {
          const c = String(o.city || '').toLowerCase();
          const s = String(o.state || '').toLowerCase();
          if (c && cleanTokensForHeader.includes(c)) { matchedLocationName = o.city; break; }
          if (s && cleanTokensForHeader.includes(s)) { matchedLocationName = o.state; break; }
        }
        const headerText = matchedLocationName ? `near *${matchedLocationName}*` : 'for you';
        fastOutput = `Here are our branches ${headerText}! 📍\\n\\n${list}`;"""

js = js.replace(old_direct_header, new_direct_header)

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
