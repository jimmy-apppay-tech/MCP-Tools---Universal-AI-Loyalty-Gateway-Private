with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Add spend_history task in gather
old_gather = """                pt_task = driver.call_and_map("point_history", path_params={"user_id": user_uid})
                vc_task = driver.call_and_map("user_vouchers", path_params={"user_id": user_uid})
                st_task = driver.call_and_map("stamp_card", query_params={"user_id": user_uid, "status": "available"})
                prof_task = driver.call_and_map("member_profile", path_params={"user_id": user_uid})
                # Strict 4.0s timeout guard to prevent Axios ECONNABORTED in n8n
                pt_res, vc_res, st_res, prof_res = await asyncio.wait_for(
                    asyncio.gather(pt_task, vc_task, st_task, prof_task, return_exceptions=True),
                    timeout=4.0
                )"""

new_gather = """                pt_task = driver.call_and_map("point_history", path_params={"user_id": user_uid})
                vc_task = driver.call_and_map("user_vouchers", path_params={"user_id": user_uid})
                st_task = driver.call_and_map("stamp_card", query_params={"user_id": user_uid, "status": "available"})
                prof_task = driver.call_and_map("member_profile", path_params={"user_id": user_uid})
                tx_task = driver.call_and_map("spend_history", path_params={"user_id": user_uid})
                # Strict 4.0s timeout guard to prevent Axios ECONNABORTED in n8n
                pt_res, vc_res, st_res, prof_res, tx_res = await asyncio.wait_for(
                    asyncio.gather(pt_task, vc_task, st_task, prof_task, tx_task, return_exceptions=True),
                    timeout=4.0
                )"""

assert old_gather in text, "old_gather not found!"
text = text.replace(old_gather, new_gather, 1)

# 2. Extract recent transactions
old_parse = """                if isinstance(prof_res, dict):
                    member_tier_name = str(prof_res.get("tier_name") or prof_res.get("tier") or "").strip()
            except Exception:
                pass"""

new_parse = """                if isinstance(prof_res, dict):
                    member_tier_name = str(prof_res.get("tier_name") or prof_res.get("tier") or "").strip()
                if isinstance(tx_res, dict):
                    raw_tx = tx_res.get("records", []) if isinstance(tx_res.get("records"), list) else []
                    for t in raw_tx[:5]:
                        if isinstance(t, dict):
                            recent_transactions.append({
                                "date": str(t.get("created_at") or "").split(" ")[0],
                                "type": str(t.get("type") or "transaction"),
                                "message": str(t.get("message") or t.get("description") or "Top-up / Spend"),
                                "amount": str(t.get("amount") or t.get("credit") or "")
                            })
            except Exception:
                pass"""

# Also initialize recent_transactions above
init_target = "member_tier_name = \"\""
new_init = "member_tier_name = \"\"\n            recent_transactions = []"

assert init_target in text, "init_target not found!"
text = text.replace(init_target, new_init, 1)

assert old_parse in text, "old_parse not found!"
text = text.replace(old_parse, new_parse, 1)

# 3. Add recent_transactions to result_obj
ret_target = "\"tier_name\": member_tier_name,"
new_ret = "\"tier_name\": member_tier_name,\n                \"recent_transactions\": recent_transactions,"

assert ret_target in text, "ret_target not found!"
text = text.replace(ret_target, new_ret, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("account_lifecycle.py updated with recent_transactions enrichment!")
