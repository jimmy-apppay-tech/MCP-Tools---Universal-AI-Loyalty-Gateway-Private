import requests, json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
wf = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers).json()
pm = next(n for n in wf['nodes'] if n['name'] == 'Parse Media & Message')
code = pm['parameters']['jsCode']

# Let's replace the whole security block with a logged version that saves exact rejection reason!
target = '''// Guard 1: Reject path traversal attacks (.., %2e, %2f, %5c, backslashes)
  const hasTraversal = mediaUrl.includes('..') || /%2e|%2f|%5c|\\\\/i.test(mediaUrl);
  if (hasTraversal) {
    console.warn(`[Security Alert] Path traversal rejected: ${mediaUrl}`);
    mediaUrl = null;
  } else {
    try {
      const parsedUrl = new URL(mediaUrl);
      const gatewayOrigin = new URL(gatewayBaseUrl).origin;

      // STRICT REGEX: Only exact allowed member endpoints on the gateway
      // Matches /api/(v2/)?(member_qr|stamp_card|voucher_photo|voucher_card)/<digits>.(png|jpg)
      const ALLOWED_MEMBER_REGEX = /^\\/api\\/(?:v2\\/)?(?:member_qr|stamp_card|voucher_photo|voucher_card)\\/(\\d{8,15})(?:_\\d+)?\\.(?:png|jpg)$/i;
      const match = parsedUrl.pathname.match(ALLOWED_MEMBER_REGEX);

      if (parsedUrl.origin === gatewayOrigin) {
        if (match) {
          const urlPhone = match[1];
          // If a mismatch is detected AND we have a verified phone, swap it to the authenticated sender
          if (verifiedPhone && urlPhone !== verifiedPhone) {
            console.warn(`[Security Alert] Swapping mismatched member asset ${urlPhone} to verified sender ${verifiedPhone}`);
            mediaUrl = `${gatewayBaseUrl}/api/v2/member_qr/${verifiedPhone}.png`;
          }
        } else {
          // Any other gateway path (e.g. /api/admin/...) is strictly REJECTED
          console.warn(`[Security Alert] Unauthorized gateway path blocked: ${parsedUrl.pathname}`);
          mediaUrl = null;
        }
      } else {
        // Dynamic per-brand image host allowlist from Gateway brand_config
        const configuredHosts = checkCRM.brand_config?.allowed_media_hosts || [
          'app360.my',
          'digitaloceanspaces.com',
          'cloudinary.com'
        ];

        const host = parsedUrl.hostname.toLowerCase();
        const isAllowedDomain = configuredHosts.some(h => {
          const cleanH = String(h).toLowerCase().trim().replace(/^https?:\\/\\//, '').replace(/\\/.*$/, '');
          return host === cleanH || host.endsWith('.' + cleanH);
        });

        if (!isAllowedDomain) {
          console.warn(`[Security Alert] Untrusted image host rejected: ${parsedUrl.origin}`);
          mediaUrl = null;
        }
      }
    } catch (err) {
      console.warn(`[Security Alert] Invalid URL format rejected: ${mediaUrl}`);
      mediaUrl = null;
    }
  }'''

# Look at target: let's inspect what is currently in code
idx = code.indexOf if hasattr(code, 'indexOf') else code.find('Guard 1: Reject path traversal')
print('Found Guard 1 at:', idx)
print(code[idx:idx+500])
