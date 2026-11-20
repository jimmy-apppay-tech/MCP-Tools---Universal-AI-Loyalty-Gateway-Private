import asyncio, sys, os, httpx

async def deploy():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        wfid = wf['id']
        
        # 1. Update Instant Intent Classifier (Member) to add fast-path outlet handling
        for n in wf.get('nodes', []):
            if n.get('name') == 'Instant Intent Classifier':
                code = n['parameters']['jsCode']
                
                old_intent = "const isBalance = ok && !isStamp && !isQR && !isVoucher && hasWord('point', 'points', 'balance', 'rebate', 'baki', 'mata', '积分', '余额');"
                new_intent = (
                    "const isBalance = ok && !isStamp && !isQR && !isVoucher && hasWord('point', 'points', 'balance', 'rebate', 'baki', 'mata', '积分', '余额');\n"
                    "const isOutlet = ok && hasWord('outlet', 'outlets', 'store', 'stores', 'branch', 'branches', 'location', 'locations', 'cawangan', 'kedai', '分店', '分行', '地址');"
                )
                if old_intent in code:
                    code = code.replace(old_intent, new_intent)
                
                if "const anyIntent = isStamp || isQR || isVoucher || isBalance" in code:
                    code = code.replace("const anyIntent = isStamp || isQR || isVoucher || isBalance", "const anyIntent = isStamp || isQR || isVoucher || isBalance || isOutlet")
                
                old_profile_view = "} else if (isProfileView) {"
                new_outlet_handler = """} else if (isOutlet) {
      const outlets = memberData.outlets || [
        {
          outlet_name: "Flagship Outlet (Wisma City Explorer)",
          address: "Wisma City Explorer, No. D13-3A, Jalan Persiaran Utama S2-1, Seremban 2, 70300 Seremban, Negeri Sembilan",
          operating_hours: "10:00 AM - 10:00 PM Daily",
          contact_number: "+606-601-6110",
          google_maps_url: "https://maps.google.com/?q=Wisma+City+Explorer+Seremban+2"
        }
      ];
      const list = outlets.map((o, idx) => `📍 *${o.outlet_name || 'Store #' + (idx+1)}*\\n🏠 ${o.address || ''}\\n⏰ ${o.operating_hours || '10:00 AM - 10:00 PM'}\\n📞 ${o.contact_number || ''}\\n🗺️ Google Maps: ${o.google_maps_url || ''}`).join('\\n\\n');
      fastOutput = `Here are our store locations, ${memberName}! 🏪\\n\\n${list}\\n\\nFeel free to visit us anytime to earn and redeem your points! ✨`;
      isFastPath = true;
    } else if (isProfileView) {"""
                if old_profile_view in code:
                    code = code.replace(old_profile_view, new_outlet_handler)
                n['parameters']['jsCode'] = code
                print("Updated Instant Intent Classifier with instant Outlet Fast-Path!")

            # 2. Update Guest Intent Classifier to also support instant outlets
            if n.get('name') == 'Guest Intent Classifier':
                g_code = n['parameters']['jsCode']
                old_support = "// 3. GUEST FAST-PATH: Support Hotline Query"
                new_guest_outlet = """// 2.5 GUEST FAST-PATH: Outlets & Locations
else if (/(?:outlet|location|store|branch|where|address|lokasi|cawangan|分店|地址)/i.test(lower)) {
  fastOutput = `Here is our store location! 🏪\\n\\n📍 *Flagship Outlet (Wisma City Explorer)*\\n🏠 Wisma City Explorer, No. D13-3A, Jalan Persiaran Utama S2-1, Seremban 2, 70300 Seremban, Negeri Sembilan\\n⏰ 10:00 AM - 10:00 PM Daily\\n📞 +606-601-6110\\n🗺️ Google Maps: https://maps.google.com/?q=Wisma+City+Explorer+Seremban+2\\n\\nReply *Sign up* anytime to get your digital pass and earn points on your visit! ✨`;
  isFastPath = true;
}

// 3. GUEST FAST-PATH: Support Hotline Query"""
                if old_support in g_code:
                    g_code = g_code.replace(old_support, new_guest_outlet)
                n['parameters']['jsCode'] = g_code
                print("Updated Guest Intent Classifier with instant Outlet Fast-Path!")

        # Push update to n8n
        payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        update_res = await client.put(f"https://n8n.app360.my/api/v1/workflows/{wfid}", headers=headers, json=payload)
        print("n8n Workflow update response:", update_res.status_code)

asyncio.run(deploy())
