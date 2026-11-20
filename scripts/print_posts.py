import urllib.request, ssl, json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    'https://oasis.api.app360.my/client/post/info',
    headers={'Content-Type': 'application/json', 'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274'}
)
with urllib.request.urlopen(req, context=ctx, timeout=10) as res:
    data = json.loads(res.read().decode('utf-8'))
    for p in data.get('posts', {}).get('data', []):
        cat = p.get('category') or {}
        print(f"Post {p.get('id')}: {p.get('title')} | Cat: {cat.get('name')} | Slug: {cat.get('slug')} | URL: {p.get('url')}")
