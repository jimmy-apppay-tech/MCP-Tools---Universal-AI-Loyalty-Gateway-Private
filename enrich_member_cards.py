with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add card_task to gather
old_gather = '''                tx_task = driver.call_and_map("spend_history", path_params={"user_id": user_uid})
                # Strict 4.0s timeout guard to prevent Axios ECONNABORTED in n8n
                pt_res, vc_res, st_res, prof_res, tx_res = await asyncio.wait_for(
                    asyncio.gather(pt_task, vc_task, st_task, prof_task, tx_task, return_exceptions=True),
                    timeout=4.0
                )'''

new_gather = '''                tx_task = driver.call_and_map("spend_history", path_params={"user_id": user_uid})
                card_task = driver.call_and_map("member_card", path_params={"user_id": user_uid})
                # Strict 4.0s timeout guard to prevent Axios ECONNABORTED in n8n
                pt_res, vc_res, st_res, prof_res, tx_res, card_res = await asyncio.wait_for(
                    asyncio.gather(pt_task, vc_task, st_task, prof_task, tx_task, card_task, return_exceptions=True),
                    timeout=4.0
                )'''

# 2. Extract membership_cards
old_extract = '''                if isinstance(tx_res, dict):
                    raw_tx = tx_res.get("records", []) if isinstance(tx_res.get("records"), list) else []
                    for t in raw_tx[:5]:
                        if isinstance(t, dict):
                            recent_transactions.append({
                                "date": str(t.get("created_at") or "").split(" ")[0],
                                "type": str(t.get("type") or "transaction"),
                                "message": str(t.get("message") or t.get("description") or "Top-up / Spend"),
                                "amount": str(t.get("amount") or t.get("credit") or "")
                            })'''

new_extract = '''                if isinstance(tx_res, dict):
                    raw_tx = tx_res.get("records", []) if isinstance(tx_res.get("records"), list) else []
                    for t in raw_tx[:5]:
                        if isinstance(t, dict):
                            recent_transactions.append({
                                "date": str(t.get("created_at") or "").split(" ")[0],
                                "type": str(t.get("type") or "transaction"),
                                "message": str(t.get("message") or t.get("description") or "Top-up / Spend"),
                                "amount": str(t.get("amount") or t.get("credit") or "")
                            })
                membership_cards = []
                if isinstance(card_res, dict):
                    raw_cards = card_res.get("_raw", {}).get("cards", {}).get("data", []) or card_res.get("cards", []) or []
                    for c in raw_cards:
                        if isinstance(c, dict):
                            membership_cards.append({
                                "id": c.get("id"),
                                "name": c.get("name") or "Membership Card",
                                "number": c.get("number") or "",
                                "expiry": c.get("expiry") or "Lifetime",
                                "status": str(c.get("status") or "active").lower()
                            })'''

# 3. Add to result_obj
old_result = '''                "recent_transactions": recent_transactions,'''
new_result = '''                "recent_transactions": recent_transactions,
                "membership_cards": membership_cards,'''

if old_gather in content and old_extract in content and old_result in content:
    content = content.replace(old_gather, new_gather, 1)
    content = content.replace(old_extract, new_extract, 1)
    content = content.replace(old_result, new_result, 1)
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully updated account_lifecycle.py with membership_cards enrichment!")
else:
    print("Failed to find target sections in account_lifecycle.py")
