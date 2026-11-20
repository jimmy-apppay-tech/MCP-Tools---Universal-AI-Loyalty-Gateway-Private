path = r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\app\mcp\domains\account_lifecycle.py'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect where old guest block is
guest_marker = '# Enrich live CRM marketing campaigns and monthly promotions in parallel for guest'
idx = text.find(guest_marker)
if idx != -1:
    idx_end = text.find('# Automatically fetch and attach the CRM registration form schema', idx)
    new_guest_enrichment = '''# Enrich live CRM marketing campaigns and monthly promotions in parallel for guest
            camps_list = []
            promos_list = []
            try:
                c_res = await driver.call_and_map("campaign_search")
                p_res = await driver.call_and_map("promotions", query_params={"category_id": 12})
                if isinstance(c_res, dict) and "campaigns" in c_res:
                    raw_c = c_res["campaigns"]
                    if isinstance(raw_c, list):
                        camps_list = [{
                            "id": c.get("id"),
                            "title": c.get("name") or c.get("title"),
                            "type": c.get("type"),
                            "trigger_value": c.get("trigger_value"),
                            "expire": c.get("expire"),
                            "image_url": c.get("image")
                        } for c in raw_c if isinstance(c, dict) and str(c.get("status", "")).lower() in ("published", "active", "true", "1")][:5]
                if isinstance(p_res, dict) and "promotions" in p_res:
                    raw_p = p_res["promotions"]
                    if isinstance(raw_p, list):
                        promos_list = [{
                            "id": p.get("id"),
                            "title": p.get("title") or p.get("name"),
                            "subtitle": p.get("subtitle") or "",
                            "image_url": p.get("image_url")
                        } for p in raw_p if isinstance(p, dict)][:5]
            except Exception as _e:
                import logging
                logging.getLogger("mcp_server").error(f"Guest enrichment error: {_e}")

            '''
    text = text[:idx] + new_guest_enrichment + text[idx_end:]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print("SUCCESSFULLY REPLACED GUEST ENRICHMENT!")
else:
    print("guest_marker not found!")
