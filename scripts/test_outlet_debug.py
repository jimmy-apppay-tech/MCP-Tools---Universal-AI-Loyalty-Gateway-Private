import asyncio, sys, os, json
os.chdir(r'C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
sys.path.insert(0, os.getcwd())

from app.mcp.domains.content import execute

async def test():
    res = await execute(topic='outlets')
    print("Content Outlets Result:\n", json.dumps(res, indent=2))

asyncio.run(test())
