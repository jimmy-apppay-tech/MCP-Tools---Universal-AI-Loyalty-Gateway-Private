with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Fix user_id stripping in get_dynamic_voucher_photo
target_uid = '''    orig_uid = str(user_id or "")
    user_id, version = _split_user_and_version(user_id, version)
    tid = tenant_manager.get_current_tenant_id()

    # Pass check: Checks if URL path contains /voucher_pass/ or if "pass" is in the version/user_id string
    path_str = request.url.path.lower()
    is_pass = "voucher_pass" in path_str or "pass" in (version or "").lower() or "pass" in orig_uid.lower()'''

replacement_uid = '''    orig_uid = str(user_id or "")
    # Clean possible _pass suffix from user_id if present
    raw_user_id = orig_uid.split("_pass")[0]
    user_id, version = _split_user_and_version(raw_user_id, version)
    tid = tenant_manager.get_current_tenant_id()

    # Pass check: Checks if URL path contains /voucher_pass/ or if "pass" is in the version/user_id string
    path_str = request.url.path.lower()
    is_pass = "voucher_pass" in path_str or "pass" in (version or "").lower() or "pass" in orig_uid.lower()'''

# 2. Fix qr_data calculation
target_render = '''    # If Use Now / Counter Pass requested, render the Oasis Counter Pass with barcode and QR code
    # Otherwise render the visual voucher card
    if is_pass:
        output = await asyncio.to_thread(
            render_oasis_counter_voucher_pass,
            brand_name=brand_name,
            member_name=fullname,
            member_id=str(actual_uid),
            reward_id=reward_id_val,
            voucher_title=voucher_title,
            voucher_code=voucher_code,
            expires_at=expires_at,
            qr_data=voucher_code,
        )'''

replacement_render = '''    # If Use Now / Counter Pass requested, render the Oasis Counter Pass with barcode and QR code
    # Otherwise render the visual voucher card
    if is_pass:
        ref_code = profile_data.get("referral_code") or "MEMBER"
        target_voucher_qr = ""
        if ref_code and reward_id_val and str(actual_uid).isdigit():
            target_voucher_qr = f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}-{reward_id_val}/179455264728df02"
        elif voucher_code and voucher_code.upper() not in ["NONE", "NULL", "VOUCHER"]:
            target_voucher_qr = voucher_code
        else:
            target_voucher_qr = f"REWARD:{reward_id_val or actual_uid}"

        output = await asyncio.to_thread(
            render_oasis_counter_voucher_pass,
            brand_name=brand_name,
            member_name=fullname,
            member_id=str(actual_uid),
            reward_id=reward_id_val,
            voucher_title=voucher_title,
            voucher_code=voucher_code,
            expires_at=expires_at,
            qr_data=target_voucher_qr,
        )'''

if target_uid in content and target_render in content:
    content = content.replace(target_uid, replacement_uid, 1)
    content = content.replace(target_render, replacement_render, 1)
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully updated routes.py with user_id fix and authentic QR generator!")
else:
    print("Target not found in routes.py! target_uid:", target_uid in content, "target_render:", target_render in content)
