import httpx
import json
import asyncio

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token, 'Content-Type': 'application/json'}

async def add_trace_node():
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        
        # Check if node already exists
        existing = [n for n in wf['nodes'] if n['name'] == 'Log Chat Trace to Gateway']
        if existing:
            print('Log Chat Trace to Gateway already exists!')
            return

        json_body = """={
  "phone": "{{ $('Extract Dynamic User').item.json.senderPhone }}",
  "user_text": "{{ $('Extract Dynamic User').item.json.userText }}",
  "reply_text": {{ JSON.stringify($json.caption || $json.text || $json.output || '') }},
  "source_type": "whatsapp_bot",
  "media_url": "{{ $json.media_url || '' }}"
}"""

        trace_node = {
            'parameters': {
                'method': 'POST',
                'url': "={{ $('Extract Dynamic User').item.json.gatewayBaseUrl || 'https://mcp-tools-universal-ai-loyalty-gateway.onrender.com' }}/api/v2/debug/trace_whatsapp",
                'sendBody': True,
                'specifyBody': 'json',
                'jsonBody': json_body,
                'options': {
                    'response': {
                        'response': {
                            'neverError': True
                        }
                    },
                    'timeout': 5000
                }
            },
            'type': 'n8n-nodes-base.httpRequest',
            'typeVersion': 4.2,
            'position': [78744, 21640],
            'id': 'log-chat-trace-to-gateway-01',
            'name': 'Log Chat Trace to Gateway'
        }
        
        wf['nodes'].append(trace_node)
        
        if 'Parse Media & Message' not in wf['connections']:
            wf['connections']['Parse Media & Message'] = {'main': [[]]}
        
        wf['connections']['Parse Media & Message']['main'][0].append({
            'node': 'Log Chat Trace to Gateway',
            'type': 'main',
            'index': 0
        })

        payload = {
            'name': wf.get('name'),
            'nodes': wf.get('nodes'),
            'connections': wf.get('connections'),
            'settings': wf.get('settings', {})
        }

        r_put = await client.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=payload)
        print('Update status:', r_put.status_code)
        if r_put.status_code == 200:
            print('Successfully connected Log Chat Trace to Gateway in live n8n workflow!')
        else:
            print('Error updating workflow:', r_put.text[:300])

if __name__ == '__main__':
    asyncio.run(add_trace_node())
