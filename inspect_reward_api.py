import requests, re

r_js = requests.get('https://oasis.member.app360.my/main.6a348fea3e882167.js')
text = r_js.text

# Let's search for "reward/" or "user/reward"
for m in re.finditer(r'reward', text, re.IGNORECASE):
    idx = m.start()
    snippet = text[max(0, idx-60):min(len(text), idx+100)]
    if 'user/reward' in snippet or 'reward/' in snippet or 'rewards/' in snippet:
        print('API SNIPPET:', snippet)
