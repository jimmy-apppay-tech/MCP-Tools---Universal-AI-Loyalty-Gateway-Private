import asyncio
import httpx

async def enforce_strict_outlet_routing():
    headers = {
        'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
        wf = r.json()
        
        # 1. Update Loyalty MCP Tool jsonBody to have distinct, clear tool descriptions for the LLM
        for n in wf['nodes']:
            if n['name'] == 'Loyalty MCP Tool':
                old_body = n['parameters']['jsonBody']
                new_body = """={\n  "tool": "{{ ['lookup_outlets', 'explore_offers_and_faq', 'list_available_vouchers', 'member_get_history'].includes($fromAI('tool_name', 'Tool choice: use \"lookup_outlets\" for store/branch/outlet/location inquiries; use \"explore_offers_and_faq\" for promos/campaigns/events; use \"list_available_vouchers\" for vouchers; use \"member_get_history\" for transaction/point history')) ? $fromAI('tool_name') : 'lookup_outlets' }}",\n  "args": {{ $fromAI('tool_args', 'JSON object of arguments for the tool', 'json') }},\n  "user_id": "{{ $('Extract Dynamic User').item.json.senderPhone }}"\n}"""
                n['parameters']['jsonBody'] = new_body
                print("Updated Loyalty MCP Tool AI description!")

            elif n['name'] == 'Loyalty Agent':
                opt = n.get('parameters', {}).get('options', {})
                sys_msg = opt.get('systemMessage', '')

                # 2. Add strict enforcement rule in prompt
                old_dispatch = "# TOOLS DISPATCH:\n- PROMOS / DEALS / CAMPAIGNS: Call `Loyalty MCP Tool` with tool_name='explore_offers_and_faq' and tool_args={'category': 'all'}."
                new_dispatch = """# TOOLS DISPATCH:
- OUTLETS / BRANCHES / STORE LOCATIONS: If customer asks anything about stores, branches, where to find us, or outlets, you MUST strictly call `Loyalty MCP Tool` with tool_name='lookup_outlets'. NEVER call explore_offers_and_faq for store/outlet questions!
- PROMOS / DEALS / CAMPAIGNS: Call `Loyalty MCP Tool` with tool_name='explore_offers_and_faq' and tool_args={'category': 'all'}."""

                if old_dispatch in sys_msg:
                    sys_msg = sys_msg.replace(old_dispatch, new_dispatch, 1)
                    opt['systemMessage'] = sys_msg
                    n['parameters']['options'] = opt
                    print("Updated Agent System Prompt for strict outlet tool dispatch!")
                else:
                    print("Warning: old_dispatch not found in system prompt")

        put_payload = {
            'name': wf['name'],
            'nodes': wf['nodes'],
            'connections': wf['connections'],
            'settings': wf.get('settings', {})
        }
        res = await client.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=put_payload)
        print('N8N update response:', res.status_code)

if __name__ == '__main__':
    asyncio.run(enforce_strict_outlet_routing())
