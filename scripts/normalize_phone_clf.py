import os
import requests

api_key = os.getenv("N8N_API_KEY", "")
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()
clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode']

target = """  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    if (CONFIRM.test(trimmed)) {
      return { ok: true, val: currentPhone };
    }
    const cleanPhone = trimmed.replace(/\\D/g, '');
    if (cleanPhone.length >= 8 && cleanPhone.length <= 15) {
      return { ok: true, val: cleanPhone };
    }
    return { ok: false, err: `Please enter a valid mobile number (e.g. 0123456789) or reply *YES* to use \\`${currentPhone}\\`.` };
  }"""

replacement = """  if (key === 'contact' || key === 'phone' || key === 'mobile') {
    if (CONFIRM.test(trimmed)) {
      return { ok: true, val: currentPhone };
    }
    let cleanPhone = trimmed.replace(/\\D/g, '');
    // Auto-normalize Malaysian local mobile numbers (e.g. 01130516004 -> 601130516004)
    if (cleanPhone.startsWith('0')) {
      cleanPhone = '60' + cleanPhone.slice(1);
    } else if (!cleanPhone.startsWith('60') && cleanPhone.length <= 10 && cleanPhone.length >= 8) {
      cleanPhone = '60' + cleanPhone;
    }
    if (cleanPhone.length >= 9 && cleanPhone.length <= 16) {
      return { ok: true, val: cleanPhone };
    }
    return { ok: false, err: `Please enter a valid mobile number (e.g. 0123456789) or reply *YES* to use \\`${currentPhone}\\`.` };
  }"""

assert target in code, "Target not found in classifier code!"
code = code.replace(target, replacement, 1)
clf['parameters']['jsCode'] = code

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('Updated classifier with country code phone normalization! Status:', res.status_code)
