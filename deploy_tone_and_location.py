import asyncio
import httpx

async def deploy_nearest_pin_and_tone():
    headers = {
        'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        
        for n in wf['nodes']:
            if n['name'] == 'Unified Intent & Registration Classifier':
                code = n['parameters']['jsCode']
                
                target_check = 'const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);'
                replacement_check = """const isLiveLocation = Boolean(userLocation && userLocation.latitude && userLocation.longitude);
const isAskingNearbyWithoutGps = !isLiveLocation && (
  /\\b(?:nearest\\s+to\\s+me|nearest\\s+me|outlet\\s+nearby|any\\s+outlet\\s+nearby|near\\s+me|branch\\s+nearby|closest\\s+to\\s+me|closest\\s+outlet|dekat\\s+saya|berhampiran)\\b/i.test(rawNorm) ||
  norm === 'nearest' || norm === 'nearby' || norm === 'near me' || norm === 'terdekat'
);"""
                code = code.replace(target_check, replacement_check, 1)

                outlet_sec_target = 'else if (isOutlet || isAllListRequest) {\n    if (isLiveLocation) {'
                outlet_sec_replacement = """else if (isOutlet || isAllListRequest) {
    if (isAskingNearbyWithoutGps) {
      delete sd.sessions[phone];
      fastOutput = "📍 To find the nearest branch to you, please share your location pin on WhatsApp (tap 📎 > Location > Send your current location), or reply with your city or area (e.g. *Puchong*, *KL*)!";
      isFastPath = true;
    } else if (isLiveLocation) {"""
                code = code.replace(outlet_sec_target, outlet_sec_replacement, 1)
                n['parameters']['jsCode'] = code
                print('Updated Classifier!')
            
            elif n['name'] == 'Loyalty Agent':
                opt = n.get('parameters', {}).get('options', {})
                sys_msg = opt.get('systemMessage', '')
                
                old_tone = """# TONE & MALAYSIAN CONVERSATIONAL ADAPTATION:
- Mirror the customer's conversational style and tone!
- If the customer uses casual Malaysian / Manglish phrasing (e.g. "got discount today ah?", "can use voucher?", "where got branch?", "boleh guna voucher tak?"):
  - Respond warmly and naturally in friendly local English/Malay (e.g. "Got, got! 🎉 There's an ongoing Spend and Win lucky draw...", "Can, can! You can use vouchers directly at the counter...").
  - Do not sound stiff, corporate, or robotic. Keep it friendly, helpful, and natural."""

                new_tone = """# TONE & BRAND VOICE (PROFESSIONAL & COURTEOUS):
- Maintain a warm, polite, and professional customer service tone at all times.
- Avoid excessive slang, exaggerated colloquialisms, or forced Manglish (e.g. DO NOT say "aiyoh", "leh", "tak dapat pull", "got, got!").
- Keep sentences concise, clear, and polite (e.g. "Hello Jimmy! Let me check the nearest branches for you.", "Certainly! You can redeem your vouchers directly at the cashier counter.").
- Be helpful and respectful without sounding rigid or robotic."""
                
                if old_tone in sys_msg:
                    sys_msg = sys_msg.replace(old_tone, new_tone)
                    opt['systemMessage'] = sys_msg
                    n['parameters']['options'] = opt
                    print('Updated Agent System Prompt Tone!')
                else:
                    print('Warning: old_tone not found exactly in agent prompt')

        put_payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        res = await client.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=put_payload)
        print('N8N update response:', res.status_code)

if __name__ == '__main__':
    asyncio.run(deploy_nearest_pin_and_tone())
