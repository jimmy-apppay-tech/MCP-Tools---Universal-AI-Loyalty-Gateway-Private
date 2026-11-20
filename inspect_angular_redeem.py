import requests, re

r_js = requests.get('https://oasis.member.app360.my/main.6a348fea3e882167.js')
text = r_js.text

# Find components or templates for reward modal or voucher redemption
for m in re.finditer(r'redeem', text, re.IGNORECASE):
    idx = m.start()
    snippet = text[max(0, idx-100):min(len(text), idx+150)]
    if any(k in snippet.lower() for k in ['qr', 'code', 'barcode', 'canvas']):
        print('REDEEM SNIPPET:', snippet)
