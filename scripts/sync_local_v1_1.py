import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base_url = 'https://n8n.app360.my/api/v1'
token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {
    'X-N8N-API-KEY': token,
    'User-Agent': 'Mozilla/5.0'
}

req = urllib.request.Request(f'{base_url}/workflows/qbs6EG2nSNfcB4w2', headers=headers)
with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
    data = json.loads(res.read().decode('utf-8'))

with open(r'c:\Users\user\Downloads\Universal Loyalty AI Agent - v1.1.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print('Updated local Universal Loyalty AI Agent - v1.1.json with the live server version!')
