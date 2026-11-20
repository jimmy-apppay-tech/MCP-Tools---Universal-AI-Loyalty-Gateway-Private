import asyncio, sys, os, httpx

async def update_guest_prompt_guard():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        wfid = wf['id']
        for n in wf['nodes']:
            if n['name'] == 'Guest Onboarding Agent (WhatsApp)':
                old_sys = n['parameters']['options']['systemMessage']
                guard = (
                    "\n\n# ZERO-HALLUCINATION RULES:\n"
                    "- Registration is handled deterministically by the system. Do NOT pretend you created an account.\n"
                    "- NEVER say 'Your membership is registered' or 'Welcome to Oasis, [name]! Your account is now registered successfully' unless the tool call explicitly returns status: 'success'.\n"
                    "- If tool call fails or returns not_found, explain politely that registration could not be completed and ask them to reply 'Sign up' to start over.\n"
                )
                if '# ZERO-HALLUCINATION RULES:' not in old_sys:
                    n['parameters']['options']['systemMessage'] = old_sys + guard
                    print('Added Zero-Hallucination guardrail to Guest Agent prompt!')

        payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        res = await client.put(f'https://n8n.app360.my/api/v1/workflows/{wfid}', headers=headers, json=payload)
        print('Guardrail deployment response:', res.status_code)

asyncio.run(update_guest_prompt_guard())
