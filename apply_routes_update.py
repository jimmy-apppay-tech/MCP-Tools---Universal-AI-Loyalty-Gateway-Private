# Script to update routes.py
with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Fix Stamp Count Total extraction
old_stamp_code = """    if isinstance(stamps_res, dict):
        raw_stamps = stamps_res.get("stamps", [])
        if isinstance(raw_stamps, list):
            current_stamps = len(raw_stamps)
    elif isinstance(stamps_res, Exception):"""

new_stamp_code = """    if isinstance(stamps_res, dict):
        raw_stamps = stamps_res.get("stamps", [])
        raw_rewards = stamps_res.get("_raw", {}).get("rewards", {}) if isinstance(stamps_res.get("_raw"), dict) else {}
        total = raw_rewards.get("total")
        if isinstance(total, int):
            current_stamps = total
        elif isinstance(raw_stamps, list):
            current_stamps = len(raw_stamps)
    elif isinstance(stamps_res, Exception):"""

assert old_stamp_code in text, "old_stamp_code not found!"
text = text.replace(old_stamp_code, new_stamp_code, 1)

# 2. Add pass=true / use_now support to voucher endpoints
old_cache_key = """    requested_cache_key = f"voucher:{user_id}:{version or ''}"
    cached_bytes = cache_manager.get_bytes(
        requested_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
    )
    if cached_bytes is not None:
        return _png_response(cached_bytes, max_age=30)

    driver = tenant_manager.get_driver(tid)
    actual_uid = await resolve_user_id(user_id) or user_id
    canonical_cache_key = f"voucher:{actual_uid}:{version or ''}"
    if canonical_cache_key != requested_cache_key:
        cached_bytes = cache_manager.get_bytes(
            canonical_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
        )
        if cached_bytes is not None:
            cache_manager.set_bytes(
                requested_cache_key, cached_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
            )
            return _png_response(cached_bytes, max_age=30)"""

new_cache_key = """    is_pass = "pass" in (version or "").lower()

    requested_cache_key = f"voucher:{user_id}:{version or ''}"
    cached_bytes = cache_manager.get_bytes(
        requested_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
    )
    if cached_bytes is not None:
        return _png_response(cached_bytes, max_age=30)

    driver = tenant_manager.get_driver(tid)
    actual_uid = await resolve_user_id(user_id) or user_id
    canonical_cache_key = f"voucher:{actual_uid}:{version or ''}"
    if canonical_cache_key != requested_cache_key:
        cached_bytes = cache_manager.get_bytes(
            canonical_cache_key, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
        )
        if cached_bytes is not None:
            cache_manager.set_bytes(
                requested_cache_key, cached_bytes, ttl_seconds=_MEDIA_CACHE_MAX_AGE_SECONDS, tenant_id=tid
            )
            return _png_response(cached_bytes, max_age=30)"""

assert old_cache_key in text, "old_cache_key not found!"
text = text.replace(old_cache_key, new_cache_key, 1)

# 3. Add router endpoints for voucher_pass
old_routes = """@router.api_route("/api/v2/voucher_card/{user_id}_{version}.png", methods=["GET", "HEAD"])
@router.api_route("/api/v2/voucher_card/{user_id}.png", methods=["GET", "HEAD"])
@router.api_route("/api/voucher_card/{user_id}.png", methods=["GET", "HEAD"])"""

new_routes = """@router.api_route("/api/v2/voucher_pass/{user_id}_{version}.png", methods=["GET", "HEAD"])
@router.api_route("/api/v2/voucher_pass/{user_id}.png", methods=["GET", "HEAD"])
@router.api_route("/api/voucher_pass/{user_id}.png", methods=["GET", "HEAD"])
@router.api_route("/api/v2/voucher_card/{user_id}_{version}.png", methods=["GET", "HEAD"])
@router.api_route("/api/v2/voucher_card/{user_id}.png", methods=["GET", "HEAD"])
@router.api_route("/api/voucher_card/{user_id}.png", methods=["GET", "HEAD"])"""

assert old_routes in text, "old_routes not found!"
text = text.replace(old_routes, new_routes, 1)

# 4. Render pass if is_pass or "pass" in request, else render voucher ticket card
old_render = """    # Render Oasis counter redemption pass with barcode and QR code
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
    )"""

new_render = """    # If Use Now / Counter Pass requested, render the Oasis Counter Pass with barcode and QR code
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
        )
    else:
        output = await asyncio.to_thread(
            render_voucher_ticket_card,
            brand_name=brand_name,
            member_name=fullname,
            member_id=str(actual_uid),
            voucher_title=voucher_title,
            voucher_value=voucher_val,
            voucher_code=voucher_code,
            expires_at=expires_at,
            target_h=300,
            voucher_img_data=voucher_img_data,
            has_qr_code=False,
        )"""

assert old_render in text, "old_render not found!"
text = text.replace(old_render, new_render, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("routes.py updated successfully!")
