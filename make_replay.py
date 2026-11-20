import requests
import json

url = 'https://n8n.app360.my/api/v1/executions/156068?includeData=true'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

res = requests.get(url, headers=headers).json()
run_data = res.get('data', {}).get('resultData', {}).get('runData', {})

ext = run_data['Extract Dynamic User'][0]['data']['main'][0][0]['json']
check_crm = run_data['Check Member In CRM'][0]['data']['main'][0][0]['json']
classifier_out = run_data['Unified Intent & Registration Classifier'][0]['data']['main'][0][0]['json']

with open('replay_156068.js', 'w', encoding='utf-8') as f:
    f.write(f"""const ext = {json.dumps(ext)};
const checkCRM = {json.dumps(check_crm)};
const inputJson = {json.dumps(classifier_out)};

const fs = require('fs');
const js = fs.readFileSync('live_pm_current.js', 'utf8');

const $ = (node) => {{
  if (node === 'Extract Dynamic User') return {{ item: {{ json: ext }}, first: () => ({{ json: ext }}) }};
  if (node === 'Check Member In CRM') return {{ item: {{ json: checkCRM }}, first: () => ({{ json: checkCRM }}) }};
  return {{}};
}};

const fn = new Function('inputJson', '$', 'return (function($json, $) {' + js + '})(inputJson, $);');

console.log('Result from exact replay:');
console.log(JSON.stringify(fn(inputJson, $), null, 2));
""")

print('Generated replay_156068.js successfully!')
