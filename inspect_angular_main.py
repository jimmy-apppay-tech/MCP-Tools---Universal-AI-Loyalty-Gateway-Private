import requests, re

r_js = requests.get('https://oasis.member.app360.my/main.6a348fea3e882167.js')
text = r_js.text

# Search for the function that creates the dynamic token:
# Look for 10-digit or timestamp generation:
matches = re.findall(r'(\w+)\s*=\s*function[^}]*Date\.now[^}]*', text)
print('Date.now matches:', len(matches))

# Look for 'qrc.tf' or how the modal builds the qr string
idx = 0
while True:
    idx = text.find('oasis', idx)
    if idx == -1:
        break
    snippet = text[max(0, idx-50):min(len(text), idx+100)]
    if 'qrc' in snippet or 'ref' in snippet:
        print('OASIS SNIPPET:', snippet)
    idx += 5
