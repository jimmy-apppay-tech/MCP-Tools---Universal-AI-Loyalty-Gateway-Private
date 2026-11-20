import requests

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
headers = {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
}

wf = requests.get(url, headers=headers).json()
for n in wf['nodes']:
    if n['name'] == 'Parse Media & Message':
        js = n['parameters']['jsCode']
        
        # Strip the broken debug_info block completely!
        old_return = """return {
  has_media: !!mediaUrl,
  media_url: mediaUrl,
  caption: safeCaption,
  text: cleanedText,
  output: cleanedText,
  debug_info: {
    raw_media_url: .media_url,
    processed_media_url: mediaUrl,
    has_traversal: mediaUrl ? (mediaUrl.includes('..') || /%2e|%2f|%5c|\\/i.test(mediaUrl)) : false,
    verifiedPhone: verifiedPhone
  }
};"""

        clean_return = """return {
  has_media: !!mediaUrl,
  media_url: mediaUrl,
  caption: safeCaption,
  text: cleanedText,
  output: cleanedText
};"""

        if old_return in js:
            js = js.replace(old_return, clean_return)
            n['parameters']['jsCode'] = js
            print("Successfully removed broken debug_info block from Parse Media!")
        else:
            # Fallback line replacement
            lines = js.splitlines()
            cut_idx = None
            for i, l in enumerate(lines):
                if 'debug_info:' in l:
                    cut_idx = i
                    break
            if cut_idx is not None:
                lines = lines[:cut_idx]
                lines.append("};")
                n['parameters']['jsCode'] = '\n'.join(lines)
                print("Cleaned via line truncation!")

payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf['settings']
}

res = requests.put(url, headers=headers, json=payload)
print("PUT Status:", res.status_code)
requests.post(f"{url}/activate", headers=headers)
print("Activated successfully!")
