import requests, re

r = requests.get('https://oasis.member.app360.my')
files = re.findall(r'src="([^"]+\.js)"', r.text)
for fn in files:
    r_js = requests.get('https://oasis.member.app360.my/' + fn)
    text = r_js.text
    for kw in ['reward', 'voucher', 'qrcode', 'token', 'barcode']:
        if kw in text:
            print(f'{fn} has keyword: {kw}')
