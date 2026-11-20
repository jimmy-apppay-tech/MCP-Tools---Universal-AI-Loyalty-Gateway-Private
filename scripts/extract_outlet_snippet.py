import requests
import re

res = requests.get('https://oasis.member.app360.my/main.8d018740d9534ef7.js')
text = res.text

# search around outlet_category
for m in re.finditer(r'outlet', text, re.IGNORECASE):
    start = max(0, m.start() - 100)
    end = min(len(text), m.end() + 150)
    snippet = text[start:end]
    if 'http' in snippet or 'client' in snippet or 'api' in snippet or 'get(' in snippet or 'post(' in snippet:
        print('SNIPPET:', snippet)
