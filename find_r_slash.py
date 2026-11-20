import requests

r_js = requests.get('https://oasis.member.app360.my/main.6a348fea3e882167.js')
text = r_js.text

idx = 0
while True:
    idx = text.find('/r/', idx)
    if idx == -1:
        break
    print('FOUND /r/:', text[max(0, idx-40):min(len(text), idx+60)])
    idx += 3
