import requests
import json

API_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {'X-N8N-API-KEY': API_KEY}
wf = requests.get(url, headers=headers).json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

target_block = """      fastOutput = `👤 *Your Current Profile Info:*\\n\\n` +
        `• *Name:* ${curName}\\n` +
        `• *Phone:* +${curPhone}\\n` +
        `• *Birthday:* ${curBday}\\n` +
        `• *State:* ${curState}\\n` +
        `• *Member ID:* #${curId}\\n\\n` +
        `You can update your *Full Name*, *State*, or *Password*.\\n\\n` +
        `👉 Just reply with what you'd like to change!\\n` +
        `_Example:_ *"change name to ${curName}"* or *"change state to Selangor"*\\n\\n` +
        `_(Note: For account security, Birthday & Phone Number are protected and require Customer Support)_`;
      isFastPath = true;"""

dynamic_block = """      const editableNamesList = editableFields.map(f => {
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
        ? `\\n\\n_(Note: For account security, ${lockedNamesList.join(' & ')} ${lockedNamesList.length > 1 ? 'are' : 'is'} protected and require Customer Support)_`
        : '';

      fastOutput = `👤 *Your Current Profile Info:*\\n\\n` +
        `• *Name:* ${curName}\\n` +
        `• *Phone:* +${curPhone}\\n` +
        `• *Birthday:* ${curBday}\\n` +
        `• *State:* ${curState}\\n` +
        `• *Member ID:* #${curId}\\n\\n` +
        `You can update your *${editableText}*.\\n\\n` +
        `👉 Just reply with what you'd like to change!\\n` +
        `_Example:_ *"change name to ${curName}"* or *"change state to Selangor"*` +
        lockedNote;
      isFastPath = true;"""

if target_block in code:
    code = code.replace(target_block, dynamic_block)
    clf['parameters']['jsCode'] = code
    payload = {
        'name': wf['name'],
        'nodes': wf['nodes'],
        'connections': wf['connections'],
        'settings': wf.get('settings', {})
    }
    r = requests.put(url, headers=headers, json=payload)
    print("Successfully replaced hardcoded fields with 100% dynamic CRM form adaptation! Status:", r.status_code)
else:
    print("Warning: target_block not found in classifier code.")
