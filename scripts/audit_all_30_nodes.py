import os
import asyncio, sys, os, httpx

async def audit():
    headers = {'X-N8N-API-KEY': os.getenv("N8N_API_KEY", "")}
    async with httpx.AsyncClient() as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        conns = wf.get('connections', {})
        for n in wf['nodes']:
            name = n['name']
            t = n['type']
            incoming = [k for k, v in conns.items() if any(t.get('node') == name for m in v.get('main', []) for t in m)]
            outgoing = [t.get('node') for m in conns.get(name, {}).get('main', []) for t in m]
            # check non-main connections (ai_tool, ai_memory, ai_languageModel)
            ai_conns = []
            for ctype in ['ai_tool', 'ai_memory', 'ai_languageModel']:
                if ctype in conns.get(name, {}):
                    ai_conns.append(f"{ctype}->{[t['node'] for t in conns[name][ctype][0]]}")
            print(f"[{t}] '{name}': in={incoming}, out={outgoing}, ai={ai_conns}")

asyncio.run(audit())
