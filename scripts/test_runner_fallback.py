import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

for tool, args in [
    ('lookup_outlets', {}),
    ('explore_offers_and_faq', {'category': 'all'}),
    ('', {})
]:
    req = urllib.request.Request(
        'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com/api/mcp_runner',
        headers={'Content-Type': 'application/json'},
        data=json.dumps({
            'tool': tool,
            'args': args,
            'user_id': '60175704922'
        }).encode('utf-8')
    )
    with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
        txt = res.read().decode('utf-8')
        print(f"tool='{tool}' -> response: {txt[:120]}")
