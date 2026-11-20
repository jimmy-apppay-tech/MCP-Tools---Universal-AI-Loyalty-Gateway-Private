import requests
import re

res = requests.get('https://oasis.member.app360.my/main.8d018740d9534ef7.js')
text = res.text

# Find where apiService or apiUrl is defined
for m in re.finditer(r'https?://[a-zA-Z0-9_\-\.]+\.app360\.my[a-zA-Z0-9_\-/]*', text):
    print('Found URL:', m.group(0))

for m in re.finditer(r'outlet_categories', text):
    start = max(0, m.start() - 150)
    end = min(len(text), m.end() + 150)
    print('Outlet Cat snippet:', text[start:end])
