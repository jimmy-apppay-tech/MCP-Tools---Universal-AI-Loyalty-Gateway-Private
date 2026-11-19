import asyncio
import httpx

async def deploy_approach_b():
    headers = {
        'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
    }
    async with httpx.AsyncClient(timeout=45) as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        
        for n in wf['nodes']:
            if n['name'] == 'Unified Intent & Registration Classifier':
                code = n['parameters']['jsCode']
                
                # 1. Define distinct otherIntents (user asked something else while editing)
                # Any intent EXCEPT isEditProfile (e.g. voucher, outlet, balance, promo, qr, history, etc.)
                old_any_intent = "const anyIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isMembershipCard || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet || isFeedback);"
                new_any_intent = """const anyIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isMembershipCard || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet || isFeedback);
const hasExplicitOtherIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isMembershipCard || isQR || isPromo || isCampaign || isStamp || isProfileView || isSignup || isOutlet || isFeedback);"""

                if old_any_intent not in code:
                    print("ERROR: old_any_intent not found in classifier code!")
                    return
                code = code.replace(old_any_intent, new_any_intent, 1)

                # 2. In session.edit_profile block:
                # If user asked an explicit other intent, DO NOT trap them!
                # Instead, set pending_interruption_reminder flag and let execution fall through to answer their question!
                old_edit_start = """if (isMember && session.edit_profile) {
  session.ts = NOW;
  const ep = session.edit_profile;
  const trimmed = userText.trim();"""

                new_edit_start = """// Approach B: Interruption & Context Stacking
// If user asks about outlets, balance, vouchers, promos, or greetings while editing, answer them first!
let interruptedEditTask = null;
if (isMember && session.edit_profile && hasExplicitOtherIntent) {
  interruptedEditTask = session.edit_profile;
  // Keep session alive so we can resume afterwards
} else if (isMember && session.edit_profile) {
  session.ts = NOW;
  const ep = session.edit_profile;
  const trimmed = userText.trim();"""

                if old_edit_start not in code:
                    print("ERROR: old_edit_start not found in classifier code!")
                    return
                code = code.replace(old_edit_start, new_edit_start, 1)

                # 3. At the end of fast-path generation (before returning final JSON):
                # If there was an interrupted edit task, append a polite, non-intrusive resumption note!
                old_end_marker = "return {\n  json: {\n    is_fast_path: isFastPath,"
                new_end_marker = """// Approach B: Context Stacking Resumption Nudge
if (interruptedEditTask && fastOutput && typeof fastOutput === 'string') {
  const pendingField = interruptedEditTask.field_name || 'profile';
  const reminder = `\\n\\n_(By the way, you were updating your *${pendingField}*. You can reply with your new info to continue, or reply *Cancel* to leave it as is.)_`;
  fastOutput += reminder;
}

return {
  json: {
    is_fast_path: isFastPath,"""

                if old_end_marker not in code:
                    print("ERROR: old_end_marker not found in classifier code!")
                    return
                code = code.replace(old_end_marker, new_end_marker, 1)

                n['parameters']['jsCode'] = code
                print("Successfully updated classifier with Approach B Interruption & Resumption Engine!")

        put_payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        res = await client.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=put_payload)
        print('N8N update response status:', res.status_code)

if __name__ == '__main__':
    asyncio.run(deploy_approach_b())
