import requests

r_js = requests.get('https://oasis.member.app360.my/main.6a348fea3e882167.js')
text = r_js.text

idx = text.find('getRewardById')
print(text[max(0, idx-100):min(len(text), idx+1000)])
