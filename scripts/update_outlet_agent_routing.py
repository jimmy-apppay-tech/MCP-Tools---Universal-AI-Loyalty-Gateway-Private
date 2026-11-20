import requests
import json

n8n_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
wf_id = 'qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': n8n_key}

r = requests.get(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers)
wf = r.json()
node = [n for n in wf.get('nodes', []) if n.get('name') == 'Unified Intent & Registration Classifier'][0]
js = node['parameters']['jsCode']

# 1. Add pattern detection for time-sensitive, condition, or reasoning queries on outlets
# e.g. "nearest opening outlet", "open now", "open right now", "still open", "which outlet is open", "open late"
old_compound = "const isCompoundQuery = (intentHits > 1) || (userText.includes(' and ') && intentHits >= 1);"
new_compound = """const isCompoundQuery = (intentHits > 1) || (userText.includes(' and ') && intentHits >= 1);

// Time-sensitive & conditional reasoning outlet queries (e.g. 'nearest opening outlet', 'open right now', 'still open')
// Bypass Fast-Path so the AI Agent can cross-check current time with operating hours!
const isTimeSensitiveOutletQuery = isOutlet && (
  /\\b(?:nearest\\s+open|nearest\\s+opening|open\\s*now|open\\s*right\\s*now|still\\s*open|currently\\s*open|which\\s*(?:one|outlet|branch|store)\\s*(?:is|are)\\s*open|open\\s*after|open\\s*late|masih\\s*buka|buka\\s*sekarang)\\b/i.test(rawNorm)
);"""

if old_compound in js:
    js = js.replace(old_compound, new_compound)
    print("Added isTimeSensitiveOutletQuery successfully!")
else:
    print("Could not find old_compound")

# 2. Add bypass in QUICK COMMANDS
old_check = "  if (isCompoundQuery) {\n    // Bypassing FastPath to let AI Concierge synthesize compound human response!"
new_check = """  if (isCompoundQuery || isTimeSensitiveOutletQuery) {
    // Bypassing FastPath to let AI Concierge evaluate operating hours and time context!"""

if old_check in js:
    js = js.replace(old_check, new_check)
    print("Added bypass check in QUICK COMMANDS successfully!")
else:
    print("Could not find old_check")

node['parameters']['jsCode'] = js

update_resp = requests.put(f'https://n8n.app360.my/api/v1/workflows/{wf_id}', headers=headers, json={
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
})
print('n8n update status:', update_resp.status_code)
