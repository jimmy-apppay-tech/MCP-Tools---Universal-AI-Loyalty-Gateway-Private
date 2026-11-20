import asyncio, sys, os, httpx

async def check():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/executions?limit=60', headers=headers)
        data = r.json().get('data', [])
        for ex in data:
            eid = ex.get('id')
            r2 = await client.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
            runData = r2.json().get('data', {}).get('resultData', {}).get('runData', {})
            extract = runData.get('Extract Dynamic User')
            if extract:
                ut = extract[0]['data']['main'][0][0]['json'].get('userText')
                created = ex.get('createdAt')
                if ut in ['Sign up', 'YES', 'Hi', 'RESET']:
                    # check node that generated the text
                    replies = []
                    if 'Guest Intent Classifier' in runData:
                        gic_out = runData['Guest Intent Classifier'][0]['data']['main'][0][0]['json']
                        replies.append(f"Guest Classifier: is_fast_path={gic_out.get('is_fast_path') or gic_out.get('isFastPath')}")
                    if 'Guest Onboarding Agent (WhatsApp)' in runData:
                        replies.append("Hit Guest LLM Agent")
                    print(f"ID {eid} | Time: {created} | User: '{ut}' | {' -> '.join(replies)}")

asyncio.run(check())
