import requests, re

r_js = requests.get('https://oasis.member.app360.my/main.6a348fea3e882167.js')
text = r_js.text

# Let's search for "voucher_code"
for m in re.finditer(r'voucher_code', text):
    idx = m.start()
    snippet = text[max(0, idx-100):min(len(text), idx+200)]
    print('VOUCHER_CODE SNIPPET:', snippet)
    print('-'*50)
