import requests

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
r = requests.get(url, headers=headers)
wf = r.json()

# 1. Update Classifier isQR
for n in wf['nodes']:
    if 'Classifier' in n['name']:
        code = n['parameters']['jsCode']
        old_is_qr = """const isQR = ok && !isStamp && (
  norm === 'qr' || norm === 'qr code' || norm === 'pass' || norm === 'card' || norm === 'kad' || norm === 'where card' || norm === 'where is my card' ||
  norm === 'barcode' || norm === 'kad ahli' || norm === '二维码' || norm === '会员卡' ||
  /(?:^|\s)(?:qr|member\\s*card|kad\\s*ahli|pass|barcode)(?:\\s|$)/i.test(rawNorm)
);"""
        new_is_qr = """const isQR = ok && !isStamp && (
  norm === 'qr' || norm === 'qr code' || norm === 'pass' || norm === 'card' || norm === 'kad' || norm === 'where card' || norm === 'where is my card' ||
  norm === 'barcode' || norm === 'kad ahli' || norm === '二维码' || norm === '会员卡' || norm === 'membership card' ||
  /(?:^|\\s)(?:qr|member\\s*card|membership\\s*card|kad\\s*ahli|pass|barcode)(?:\\s|$)/i.test(rawNorm) ||
  hasWord('qr', 'qr code', 'member card', 'membership card', 'pass', 'barcode', 'kad ahli')
);"""
        if old_is_qr in code:
            n['parameters']['jsCode'] = code.replace(old_is_qr, new_is_qr, 1)
            print("Classifier updated with membership card in isQR!")
        else:
            print("old_is_qr not found in Classifier!")

# 2. Update Loyalty Concierge Agent systemMessage to use timestamp cache-buster
for n in wf['nodes']:
    if 'Loyalty Concierge Agent' in n['name']:
        sysMsg = n['parameters']['options']['systemMessage']
        old_agent_rule = "- MEMBER PASS / QR: Output [MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/<phone>.png] followed by short member card details."
        new_agent_rule = "- MEMBER PASS / QR: Output [MEDIA_IMAGE: https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/v2/member_qr/<phone>_" + "${Date.now()}" + ".png] followed by short member card details."
        if old_agent_rule in sysMsg:
            n['parameters']['options']['systemMessage'] = sysMsg.replace(old_agent_rule, new_agent_rule, 1)
            print("Agent prompt updated with cache-buster!")

# 3. Update Parse Media & Message to append cachebuster to member_qr if missing
for n in wf['nodes']:
    if 'Parse Media & Message' in n['name']:
        pmCode = n['parameters']['jsCode']
        old_replace_rule = "return `${cleanGatewayOrigin}/api/v2/member_qr/${verifiedPhone}.png`;"
        new_replace_rule = "return `${cleanGatewayOrigin}/api/v2/member_qr/${verifiedPhone}_${Date.now()}.png`;"
        if old_replace_rule in pmCode:
            # Also ensure if url ends with /<phone>.png without timestamp, append timestamp
            pmCode = pmCode.replace(old_replace_rule, new_replace_rule, 1)
        
        target_check = "if (pathMatch) {"
        replacement_check = """if (pathMatch) {
      if (url.includes('/member_qr/') && !url.includes('_')) {
        return url.replace('.png', `_${Date.now()}.png`);
      }"""
        if target_check in pmCode:
            pmCode = pmCode.replace(target_check, replacement_check, 1)
            n['parameters']['jsCode'] = pmCode
            print("Parse Media & Message updated with automatic cache-buster for member_qr!")

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
put_r = requests.put(url, headers=headers, json=payload)
print("Saved workflow! Status:", put_r.status_code)
