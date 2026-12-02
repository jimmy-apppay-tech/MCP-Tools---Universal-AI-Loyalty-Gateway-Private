import os
import asyncio, sys, os, httpx, json

async def test():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/executions/154900?includeData=true', headers=headers)
        ex = r.json()
        runData = ex.get('data', {}).get('resultData', {}).get('runData', {})
        tool_data = runData.get('Member MCP Tool', [])
        print("MEMBER MCP TOOL EXECUTION RUN DATA:")
        print(json.dumps(tool_data, indent=2))

asyncio.run(test())
