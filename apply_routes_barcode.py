routes_path = 'c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py'

with open(routes_path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '''        img_buffer = await asyncio.to_thread(
            render_member_qr_badge,
            brand_name=brand_name,
            member_name=member_name,
            member_id=str(actual_uid),
            qr_data=crm_qr,'''

replacement = '''        # Fetch member contact phone or barcode for 1D laser scanner gun
        barcode_val = str(profile_data.get("contact") or profile_data.get("phone") or clean_uid or actual_uid).strip()

        img_buffer = await asyncio.to_thread(
            render_member_qr_badge,
            brand_name=brand_name,
            member_name=member_name,
            member_id=str(actual_uid),
            barcode_data=barcode_val,
            qr_data=crm_qr,'''

if target in content:
    content = content.replace(target, replacement, 1)
    with open(routes_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully updated routes.py with barcode_data!")
else:
    print("Target not found in routes.py")
