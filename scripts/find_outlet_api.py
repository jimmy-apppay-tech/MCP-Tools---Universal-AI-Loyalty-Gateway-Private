import requests
import re

r = requests.get('https://oasis.member.app360.my/tabs/outlet?label=Outlets')
scripts = re.findall(r'src="([^"]+\.js)"', r.text)
print('Scripts found:', scripts)

for s in scripts:
    js_url = f'https://oasis.member.app360.my/{s}' if not s.startswith('http') else s
    res = requests.get(js_url)
    matches = re.findall(r'/[a-zA-Z0-9_\-/]+', res.text)
    outlet_matches = [m for m in matches if any(k in m.lower() for k in ['outlet', 'branch', 'store', 'puchong'])]
    if outlet_matches:
        print(s, set(outlet_matches[:10]))
