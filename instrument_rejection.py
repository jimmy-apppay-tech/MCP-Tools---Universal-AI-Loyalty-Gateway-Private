import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
code = pm['parameters']['jsCode']

# We will instrument section 3 by recording rejection reason into let rejectReason = null;
# And putting rejectReason into the output _trace!
# Let's inspect lines 112 to 167
needle = """if (mediaUrl) {
  mediaUrl = String(mediaUrl).trim();"""

replacement = """let rejectReason = null;
let securityStep = null;
if (mediaUrl) {
  mediaUrl = String(mediaUrl).trim();"""

code = code.replace(needle, replacement)

code = code.replace("console.warn(`[Security Alert] Path traversal rejected: ${mediaUrl}`);\n    mediaUrl = null;", "rejectReason = 'path_traversal'; mediaUrl = null;")
code = code.replace("console.warn(`[Security Alert] Unauthorized gateway path blocked: ${parsedUrl.pathname}`);\n          mediaUrl = null;", "rejectReason = 'unauthorized_gateway_path: ' + parsedUrl.pathname; mediaUrl = null;")
code = code.replace("console.warn(`[Security Alert] Untrusted image host rejected: ${parsedUrl.origin}`);\n          mediaUrl = null;", "rejectReason = 'untrusted_host: ' + parsedUrl.origin + ' (allowed: ' + JSON.stringify(configuredHosts) + ')'; mediaUrl = null;")
code = code.replace("console.warn(`[Security Alert] Invalid URL format rejected: ${mediaUrl}`);\n      mediaUrl = null;", "rejectReason = 'invalid_url: ' + String(err); mediaUrl = null;")

# In _trace:
code = code.replace("mediaUrl_val: mediaUrl", "mediaUrl_val: mediaUrl, rejectReason: rejectReason, gatewayBaseUrl: gatewayBaseUrl, verifiedPhone: verifiedPhone")

pm['parameters']['jsCode'] = code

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
