import httpx
import json
import asyncio
import time
from datetime import datetime

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': token}

async def analyze():
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.get('https://n8n.app360.my/api/v1/executions?workflowId=qbs6EG2nSNfcB4w2&limit=100', headers=headers)
        meta_list = r.json().get('data', [])
        print(f"Total executions fetched: {len(meta_list)}")

        stats = {
            "total": len(meta_list),
            "status_receipts": 0,
            "keep_alive_pings": 0,
            "user_messages": 0,
            "fast_path": 0,
            "agent_path": 0,
            "other_path": 0,
            "errors": 0,
            "fast_path_durations": [],
            "agent_durations": [],
            "stage_latencies_fast": {
                "debounce": [],
                "mark_read": [],
                "check_crm": [],
                "classifier": [],
                "parse_media": [],
                "bubble_loop": [],
                "send_reply": []
            },
            "stage_latencies_agent": {
                "debounce": [],
                "mark_read": [],
                "check_crm": [],
                "classifier": [],
                "agent": [],
                "parse_media": [],
                "bubble_loop": [],
                "send_reply": []
            },
            "agent_token_data": [],
            "agent_bound_kinds": [],
            "waste_cases": [],
            "tool_calls_breakdown": {}
        }

        # Analyze each execution
        count = 0
        for meta in meta_list:
            count += 1
            eid = meta['id']
            status = meta.get('status')
            started_at = meta.get('startedAt')
            stopped_at = meta.get('stoppedAt')
            
            # Duration calculation
            total_duration_ms = 0
            if started_at and stopped_at:
                t0 = datetime.fromisoformat(started_at.replace('Z', '+00:00')).timestamp()
                t1 = datetime.fromisoformat(stopped_at.replace('Z', '+00:00')).timestamp()
                total_duration_ms = (t1 - t0) * 1000

            try:
                r_exec = await client.get(f'https://n8n.app360.my/api/v1/executions/{eid}?includeData=true', headers=headers)
                exec_data = r_exec.json().get('data', {})
                run_data = exec_data.get('resultData', {}).get('runData', {})
            except Exception as e:
                print(f"Failed to fetch #{eid}: {e}")
                continue

            # Classify execution type
            if 'Keep-Alive Schedule (Every 10m)' in run_data:
                stats["keep_alive_pings"] += 1
                continue

            if 'Filter Status Receipts' in run_data and 'Extract Dynamic User' not in run_data:
                stats["status_receipts"] += 1
                continue

            if 'Extract Dynamic User' not in run_data:
                stats["other_path"] += 1
                continue

            stats["user_messages"] += 1
            
            # Extract basic message info safely (no PII)
            user_node_out = run_data['Extract Dynamic User'][0].get('data', {}).get('main', [[{}]])[0][0].get('json', {})
            raw_text = str(user_node_out.get('userText', '')).strip()
            
            # Categorize text safely for audit
            text_category = "unknown"
            low_text = raw_text.lower()
            if any(w in low_text for w in ['point', 'balance', 'mata']):
                text_category = "points/balance query"
            elif any(w in low_text for w in ['qr', 'card', 'kad']):
                text_category = "qr/card query"
            elif any(w in low_text for w in ['menu', 'help', 'tolong']):
                text_category = "menu/help command"
            elif any(w in low_text for w in ['sign up', 'register', 'daftar', 'male', 'female']):
                text_category = "registration flow"
            elif any(w in low_text for w in ['voucher', 'baucar', 'promo']):
                text_category = "vouchers/promos"
            elif any(w in low_text for w in ['stamp', 'cop']):
                text_category = "stamp card"
            elif any(w in low_text for w in ['outlet', 'location', 'kedai', 'cawangan']):
                text_category = "outlets/locations"
            elif any(w in low_text for w in ['use now', 'redeem', 'tebus']):
                text_category = "voucher redemption"
            elif raw_text.isdigit() and len(raw_text) == 4:
                text_category = "security pin attempt"
            else:
                text_category = f"freeform question ({len(raw_text)} chars)"

            # Check if agent was invoked
            has_agent = 'Loyalty Agent' in run_data
            has_fast_path = 'Is Fast-Path?' in run_data and not has_agent

            if has_agent:
                stats["agent_path"] += 1
                stats["agent_durations"].append(total_duration_ms)
                
                # Measure agent tokens & metadata
                agent_runs = run_data.get('Loyalty Agent', [])
                if agent_runs:
                    agent_run = agent_runs[0]
                    exec_time = agent_run.get('executionTime', 0)
                    agent_out = agent_run.get('data', {}).get('main', [[{}]])[0][0].get('json', {})
                    
                    # Token counts
                    # Check if token metrics are available in response
                    token_info = agent_out.get('tokenUsage') or agent_out.get('usage') or agent_out.get('metadata', {}).get('tokenUsage')
                    
                    # Tool calls by agent
                    tools_called = []
                    if 'Loyalty MCP Tool' in run_data:
                        for tool_run in run_data['Loyalty MCP Tool']:
                            tool_out = tool_run.get('data', {}).get('main', [[{}]])[0]
                            for it in tool_out:
                                t_json = it.get('json', {})
                                t_name = str(t_json.get('tool') or t_json.get('name') or 'unknown_tool')
                                tools_called.append(t_name)
                                stats["tool_calls_breakdown"][t_name] = stats["tool_calls_breakdown"].get(t_name, 0) + 1
                    
                    stats["agent_token_data"].append({
                        "eid": eid,
                        "text_category": text_category,
                        "execution_time_ms": exec_time,
                        "tools_called": tools_called,
                        "token_info": token_info
                    })
                    
                    # Candidate for fast-path?
                    if text_category in ["points/balance query", "qr/card query", "vouchers/promos", "stamp card", "outlets/locations"]:
                        stats["agent_bound_kinds"].append({
                            "eid": eid,
                            "category": text_category,
                            "tools_called": tools_called
                        })

                # Measure node-by-node latencies
                for node_name, stage_key in [
                    ('Debounce Inbound Buffer', 'debounce'),
                    ('Mark as Read & Show Typing Indicator', 'mark_read'),
                    ('Check Member In CRM', 'check_crm'),
                    ('Unified Intent & Registration Classifier', 'classifier'),
                    ('Loyalty Agent', 'agent'),
                    ('Parse Media & Message', 'parse_media'),
                    ('Send WhatsApp Reply', 'send_reply')
                ]:
                    if node_name in run_data:
                        stats["stage_latencies_agent"][stage_key].append(run_data[node_name][0].get('executionTime', 0))

            elif has_fast_path:
                stats["fast_path"] += 1
                stats["fast_path_durations"].append(total_duration_ms)
                
                for node_name, stage_key in [
                    ('Debounce Inbound Buffer', 'debounce'),
                    ('Mark as Read & Show Typing Indicator', 'mark_read'),
                    ('Check Member In CRM', 'check_crm'),
                    ('Unified Intent & Registration Classifier', 'classifier'),
                    ('Parse Media & Message', 'parse_media'),
                    ('Send WhatsApp Reply', 'send_reply')
                ]:
                    if node_name in run_data:
                        stats["stage_latencies_fast"][stage_key].append(run_data[node_name][0].get('executionTime', 0))

        # Output Summary
        with open('audit_results.json', 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2)
        print("Audit analysis complete! Saved to audit_results.json")

if __name__ == '__main__':
    asyncio.run(analyze())
