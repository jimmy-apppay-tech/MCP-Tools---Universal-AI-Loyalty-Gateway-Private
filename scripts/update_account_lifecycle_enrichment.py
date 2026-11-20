import sys, os, asyncio

path = r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\app\mcp\domains\account_lifecycle.py'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# We want to replace the result_obj generation for both registered member and unregistered guest
# Let's locate the start of result_obj for matched_user
old_block_start = '            brand_name = driver.get_setting("brand_name", "Loyalty")'
idx_start = text.find(old_block_start)

# Locate the end of the check_availability block (which ends right before '    # Action 2: Dynamic Form Schema Retrieval')
end_marker = '    # Action 2: Dynamic Form Schema Retrieval'
idx_end = text.find(end_marker)

print('idx_start:', idx_start)
print('idx_end:', idx_end)

if idx_start != -1 and idx_end != -1:
    new_block = '''            brand_name = driver.get_setting("brand_name", "Loyalty")
            outlets_data = driver.get_setting("outlets", [])
            outlets_page_url = driver.get_setting("outlets_page_url", "https://oasis.member.app360.my/tabs/outlet?label=Outlets")
            campaigns_page_url = driver.get_setting("campaigns_page_url", "https://oasis.member.app360.my/tabs/campaign?label=Campaigns")
            promotions_page_url = driver.get_setting("promotions_page_url", "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12")

            # Enrich live CRM marketing campaigns and monthly promotions in parallel
            camps_list = []
            promos_list = []
            try:
                camp_task = driver.call_and_map("campaign_search")
                promo_task = driver.call_and_map("promotions", query_params={"category_id": 12})
                c_res, p_res = await asyncio.wait_for(
                    asyncio.gather(camp_task, promo_task, return_exceptions=True),
                    timeout=3.0
                )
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
            except Exception:
                pass

            result_obj = {
                "status": "already_registered",
                "is_available": False,
                "brand_name": brand_name,
                "user_id": user_uid,
                "member_name": matched_user.get("fullname") or matched_user.get("name"),
                "birthday": raw_bday or None,
                "birthday_month": bday_month,
                "state": STATE_CODE_TO_NAME.get(str(matched_user.get("state_code") or matched_user.get("state") or "").upper(), matched_user.get("state_code") or matched_user.get("state") or ""), 
                "state_code": matched_user.get("state_code") or "",
                "contact": matched_user.get("contact") or phone_or_keyword,
                "point_balance": points,
                "cash_rebate_value": rebate_val,
                "vouchers_count": vouchers_count,
                "outlets": outlets_data,
                "outlets_page_url": outlets_page_url,
                "campaigns_page_url": campaigns_page_url,
                "promotions_page_url": promotions_page_url,
                "campaigns": camps_list,
                "promotions": promos_list,
                "session_epoch": epoch,
                "message": f"Member is already registered under ID #{user_uid} ({matched_user.get('fullname')})."
            }
            cache_manager.set(cache_key, result_obj, ttl_seconds=60)
            return result_obj
        else:
            brand_name = driver.get_setting("brand_name", "Loyalty")
            outlets_data = driver.get_setting("outlets", [])
            outlets_page_url = driver.get_setting("outlets_page_url", "https://oasis.member.app360.my/tabs/outlet?label=Outlets")
            campaigns_page_url = driver.get_setting("campaigns_page_url", "https://oasis.member.app360.my/tabs/campaign?label=Campaigns")
            promotions_page_url = driver.get_setting("promotions_page_url", "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12")

            # Enrich live CRM marketing campaigns and monthly promotions in parallel for guest
            camps_list = []
            promos_list = []
            try:
                camp_task = driver.call_and_map("campaign_search")
                promo_task = driver.call_and_map("promotions", query_params={"category_id": 12})
                c_res, p_res = await asyncio.wait_for(
                    asyncio.gather(camp_task, promo_task, return_exceptions=True),
                    timeout=3.0
                )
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
            except Exception:
                pass

            # Automatically fetch and attach the CRM registration form schema for unregistered guests
            form_schema = []
            try:
                form_res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})
                cols = form_res.get("columns", []) if isinstance(form_res, dict) else []
                if isinstance(cols, list):
                    for f in cols:
                        if isinstance(f, dict):
                            form_schema.append({
                                "field_id": f.get("id"),
                                "field_name": f.get("name") or f.get("title"),
                                "field_key": f.get("prefill") or str(f.get("name", "")).lower().replace(" ", "_"),
                                "type": f.get("type", "text"),
                                "is_required": bool(f.get("required", 0)),
                                "options": f.get("select_options") or None,
                                "is_editable": bool(f.get("editable", 1))
                            })
            except Exception:
                pass

            return {
                "status": "available",
                "is_available": True,
                "brand_name": brand_name,
                "contact": phone_or_keyword,
                "outlets": outlets_data,
                "outlets_page_url": outlets_page_url,
                "campaigns_page_url": campaigns_page_url,
                "promotions_page_url": promotions_page_url,
                "campaigns": camps_list,
                "promotions": promos_list,
                "registration_fields": form_schema,
                "session_epoch": epoch,
                "message": f"Phone number/identifier '{phone_or_keyword}' is available for new registration."
            }\n\n'''

    updated_text = text[:idx_start] + new_block + text[idx_end:]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(updated_text)
    print('SUCCESSFULLY REPLACED AND SAVED!')
else:
    print('ERROR: could not locate start or end indices!')
