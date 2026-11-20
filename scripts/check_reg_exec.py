import asyncio, sys, os, httpx, json

async def check():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/executions?limit=15', headers=headers)
        for ex in r.json().get('data', []):
            eid = ex.get('id')
            r2 = await client.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
            runData = r2.json().get('data', {}).get('resultData', {}).get('runData', {})
            extract = runData.get('Extract Dynamic User')
            if extract:
                ut = extract[0]['data']['main'][0][0]['json'].get('userText')
                print(f"Execution {eid}: '{ut}'")
                for k in ['Direct Register CRM', 'Format Register Reply', 'Guest Onboarding Agent (WhatsApp)', 'Is Registration Submit?']:
                    if k in runData:
                        print(f"   Node {k}: {str(runData[k][0]['data'])[:200]}")

asyncio.run(check())
