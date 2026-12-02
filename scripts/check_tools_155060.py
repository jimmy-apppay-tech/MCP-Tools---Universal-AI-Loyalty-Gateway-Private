import os
import asyncio, httpx, json

async def check():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        for eid in ['155060', '155063', '155047']:
            r2 = await client.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
            runData = r2.json().get('data', {}).get('resultData', {}).get('runData', {})
            tool = runData.get('Member MCP Tool', []) or runData.get('Guest MCP Tool', [])
            print(f'=== EID {eid} ===')
            if tool:
                call_info = tool[0].get('data', {}).get('ai_tool', [[{}]])[0][0].get('json', {})
                print('Tool returned:', json.dumps(call_info, indent=2)[:500])

asyncio.run(check())
