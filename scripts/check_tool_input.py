import asyncio, httpx, json

async def check():
    headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
    async with httpx.AsyncClient() as client:
        r2 = await client.get('https://n8n.app360.my/api/v1/executions/155060?includeData=true', headers=headers)
        runData = r2.json().get('data', {}).get('resultData', {}).get('runData', {})
        tool = runData.get('Member MCP Tool', [])
        print('Tool input in 155060:')
        print(json.dumps(tool[0].get('data', {}).get('ai_tool', [[{}]])[0][0].get('json', {}), indent=2)[:300])
        print('Tool inputOverride:')
        print(json.dumps(tool[0].get('inputOverride', {}), indent=2))

asyncio.run(check())
