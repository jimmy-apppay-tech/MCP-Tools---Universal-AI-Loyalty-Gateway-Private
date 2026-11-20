import asyncio
import httpx

async def deploy_expired_vouchers_feature():
    headers = {
        'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
    }
    async with httpx.AsyncClient(timeout=45) as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        
        for n in wf['nodes']:
            if n['name'] == 'Unified Intent & Registration Classifier':
                code = n['parameters']['jsCode']
                
                # 1. Define isExpiredVoucher intent
                old_intent = "const isVoucher = ok && !isStamp && !isQR && !isUseNow && ("
                new_intent = """const isExpiredVoucher = ok && !isStamp && !isQR && (
  /\\b(?:expired\\s*voucher|expired\\s*vouchers|past\\s*voucher|past\\s*vouchers|used\\s*voucher|used\\s*vouchers|baucar\\s*luput|baucar\\s*lama|voucher\\s*history|voucher\\s*expired|vouchers\\s*expired)\\b/i.test(rawNorm) ||
  hasWord('expired voucher', 'expired vouchers', 'past voucher', 'past vouchers', 'baucar luput', 'voucher history')
);
const isVoucher = ok && !isStamp && !isQR && !isUseNow && !isExpiredVoucher && ("""

                if old_intent not in code:
                    print("ERROR: old_intent not found in classifier code!")
                    return
                code = code.replace(old_intent, new_intent, 1)

                # Add isExpiredVoucher to anyIntent and hasExplicitOtherIntent
                code = code.replace(
                    "const anyIntent = (isLiveLocation ||",
                    "const anyIntent = (isExpiredVoucher || isLiveLocation ||",
                    1
                )
                code = code.replace(
                    "const hasExplicitOtherIntent = (isLiveLocation ||",
                    "const hasExplicitOtherIntent = (isExpiredVoucher || isLiveLocation ||",
                    1
                )

                # 2. Add EXPIRED VOUCHERS section right above // VOUCHERS
                old_v_sec = "  // VOUCHERS (Show voucher card ticket first)\n  else if (isVoucher) {"
                new_v_sec = """  // EXPIRED & PAST VOUCHERS (Historical Transparency Query)
  else if (isExpiredVoucher) {
    if (isMember) {
      const expiredVouchers = Array.isArray(checkCRM.expired_vouchers) ? checkCRM.expired_vouchers : [];
      if (expiredVouchers.length === 0) {
        fastOutput = `You don't have any expired or used vouchers in your history! 😊\\n\\nReply *Voucher* to view your active vouchers, or *Promos* to discover new rewards. ✨`;
      } else {
        const lines = expiredVouchers.slice(0, 5).map(v => {
          const statusIcon = (v.status === 'redeemed' || v.status === 'used') ? '✅ *Redeemed*' : '❌ *Expired*';
          const expDate = v.expires_at ? v.expires_at.split(' ')[0] : 'Past';
          return `• *${v.title}* (${statusIcon})\\n  Code: \`${v.code || 'N/A'}\` • Expiry: ${expDate}`;
        });
        fastOutput = `⏳ *Your Past & Expired Vouchers:*\\n\\n${lines.join('\\n\\n')}\\n\\n_(Note: Expired vouchers cannot be redeemed. Reply *Voucher* to view your active ones!)_`;
      }
    } else {
      fastOutput = `You are browsing as a guest! Reply *Sign up* anytime to start earning points and vouchers. ✨`;
    }
    isFastPath = true;
  }

  // VOUCHERS (Show voucher card ticket first)
  else if (isVoucher) {"""

                if old_v_sec not in code:
                    print("ERROR: old_v_sec not found in classifier code!")
                    return
                code = code.replace(old_v_sec, new_v_sec, 1)

                n['parameters']['jsCode'] = code
                print("Updated Classifier with Expired Vouchers Support!")

        put_payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        res = await client.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=put_payload)
        print('N8N update response status:', res.status_code)

if __name__ == '__main__':
    asyncio.run(deploy_expired_vouchers_feature())
