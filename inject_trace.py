import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')

# We will inject step logging into Parse Media & Message
# So we can see step by step what actually happens!
code = pm['parameters']['jsCode']

# Let's replace the last return statement with explicit debug data
old_ret = '''return {
  has_media: !!mediaUrl,
  media_url: mediaUrl,
  caption: safeCaption,
  text: cleanedText,
  output: cleanedText,
};'''

new_ret = '''return {
  has_media: !!mediaUrl,
  media_url: mediaUrl,
  caption: safeCaption,
  text: cleanedText,
  output: cleanedText,
  _trace: {
    had_mediaUrl_extracted: Boolean(mediaUrl),
    rawOutput_type: typeof rawOutput,
    rawOutput_preview: String(rawOutput || '').slice(0, 100),
    mediaUrl_val: mediaUrl
  }
};'''

if old_ret in code:
    pm['parameters']['jsCode'] = code.replace(old_ret, new_ret)
    clean_payload = {
        'name': wf.get('name'),
        'nodes': wf.get('nodes'),
        'connections': wf.get('connections'),
        'settings': wf.get('settings')
    }
    res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
    print("PUT status:", res.status_code)
    act = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
    print("Activate status:", act.status_code)
else:
    print("Old return not found!")
