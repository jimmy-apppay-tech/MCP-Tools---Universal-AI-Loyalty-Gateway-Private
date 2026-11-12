

MALAYSIA_STATES = {

    "johor": "MY-01", "kedah": "MY-02", "kelantan": "MY-03", "melaka": "MY-04",

    "malacca": "MY-04", "negeri sembilan": "MY-05", "pahang": "MY-06", "penang": "MY-07",

    "pulau pinang": "MY-07", "perak": "MY-08", "perlis": "MY-09", "selangor": "MY-10",

    "terengganu": "MY-11", "sabah": "MY-12", "sarawak": "MY-13",

    "kuala lumpur": "MY-14", "wilayah persekutuan kuala lumpur": "MY-14", "kl": "MY-14",

    "labuan": "MY-15", "wilayah persekutuan labuan": "MY-15",

    "putrajaya": "MY-16", "wilayah persekutuan putrajaya": "MY-16"

}



STATE_CODE_TO_NAME = {

    "MY-01": "Johor", "MY-02": "Kedah", "MY-03": "Kelantan", "MY-04": "Melaka",

    "MY-05": "Negeri Sembilan", "MY-06": "Pahang", "MY-07": "Penang", "MY-08": "Perak",

    "MY-09": "Perlis", "MY-10": "Selangor", "MY-11": "Terengganu", "MY-12": "Sabah",

    "MY-13": "Sarawak", "MY-14": "Kuala Lumpur", "MY-15": "Labuan", "MY-16": "Putrajaya"

}



"""

Tool 8: Account Lifecycle & Dynamic Registration Domain

100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.

Dynamic CRM Form inspection, customer registration, member availability check, profile updates, and digital wallet top-up requests.

"""



from typing import Dict, Any, Optional

from app.services.tenant_manager import tenant_manager

from app.mcp.utils.resolver import resolve_user_id

from app.core.security_vault import security_vault

from app.core.cache import cache_manager



SCHEMA = {
    "name": "member_manage_account",

    "description": (

        "Manage member onboarding, check member registration availability by phone/email, "

        "inspect live dynamic CRM form schemas, and register new members into the loyalty system."

    ),

    "inputSchema": {

        "type": "object",

        "properties": {

            "action": {

                "type": "string",

                "enum": ["check_availability", "get_form", "register", "update_profile", "topup"],

                "description": (

                    "Lifecycle action to execute:\n"

                    "- 'check_availability': Check if a phone number or email is already registered before onboarding.\n"

                    "- 'get_form': Inspect live registration form schema and mandatory fields from CRM.\n"

                    "- 'register': Onboard a new member into the loyalty system.\n"

                    "- 'update_profile': Update contact or demographic details for an existing member.\n"

                    "- 'topup': Generate an automated balance top-up payment gateway request."

                )

            },

            "user_id": {

                "type": "string",

                "description": "Phone number, email, or User ID to check or update."

            },

            "form_id": {

                "type": "integer",

                "default": 1,

                "description": "Form ID for dynamic schema retrieval (default is 1 for primary member registration)."

            },

            "data": {

                "type": "object",

                "description": "Form payloads matching the dynamic CRM form schema or update/topup payload."

            }

        },

        "required": ["action"]

    }

}



async def execute(

    action: str,

    form_id: int = 1,

    user_id: Optional[str] = None,

    data: Optional[Dict[str, Any]] = None,

    **kwargs

) -> Dict[str, Any]:

    """Execute customer lifecycle actions."""

    data = data or {}

    driver = tenant_manager.get_driver()



    # Action 1: Dynamic Member Availability Check

    if action == "check_availability":

        phone_or_keyword = str(user_id or data.get("phone") or data.get("contact") or kwargs.get("contact") or "").strip()

        if not phone_or_keyword:

            return {"status": "error", "message": "user_id (phone number or email) is required to check availability."}



        # 60s Fast-Cache: Answers repeat inquiries in < 5ms without hammering CRM API

        cache_key = f"avail:{phone_or_keyword}"

        cached_result = cache_manager.get(cache_key)

        if cached_result:

            return cached_result



        epoch = cache_manager.get_session_epoch(phone_or_keyword)



        res = await driver.call_and_map("search_user", query_params={"keyword": phone_or_keyword})

        users = res.get("users", []) if isinstance(res, dict) else []

        if not isinstance(users, list):

            users = []



        # Check if phone or email already matches an existing member

        matched_user = None

        for u in users:

            if not isinstance(u, dict):

                continue

            contact = str(u.get("contact") or u.get("phone") or u.get("mobile") or "")

            if contact and (contact.endswith(phone_or_keyword) or phone_or_keyword.endswith(contact)):

                matched_user = u

                break

            email = str(u.get("email") or "")

            if email and email.lower() == phone_or_keyword.lower():

                matched_user = u

                break



        if matched_user:

            # Parallel enrichment for maximum speed (asyncio.gather)

            import asyncio

            user_uid = str(matched_user.get("id") or matched_user.get("user_id"))

            points = 0

            vouchers_count = 0

            

            try:

                pt_task = driver.call_and_map("point_history", path_params={"user_id": user_uid})

                vc_task = driver.call_and_map("user_vouchers", path_params={"user_id": user_uid})

                # Strict 4.0s timeout guard to prevent Axios ECONNABORTED in n8n

                pt_res, vc_res = await asyncio.wait_for(

                    asyncio.gather(pt_task, vc_task, return_exceptions=True),

                    timeout=4.0

                )

                

                if isinstance(pt_res, dict):

                    points = int(pt_res.get("balance") or 0)

                if isinstance(vc_res, dict):

                    raw_v = vc_res.get("records", []) if isinstance(vc_res, dict) else []

                    vouchers_count = len([v for v in raw_v if isinstance(v, dict) and str(v.get("type", "")).strip().lower() != "stamp" and str(v.get("status", "")).lower() in ("active", "valid", "available")])

            except Exception:

                pass



            rebate_ratio = float(driver.get_setting("points_to_cash_ratio", 0.01))

            rebate_val = f"RM {round(float(points) * rebate_ratio, 2):.2f}"



            # Extract birthday month (1-12) if available

            raw_bday = str(matched_user.get("birthday") or "")

            bday_month = None

            if len(raw_bday) >= 7 and "-" in raw_bday:

                try:

                    parts = raw_bday.split("-")

                    bday_month = int(parts[1])

                except Exception:

                    pass



            brand_name = driver.get_setting("brand_name", "Loyalty")
            currency = driver.get_setting("currency", "RM")
            allowed_hosts = driver.get_setting("allowed_media_hosts", ["app360.my", "digitaloceanspaces.com", "cloudinary.com"])
            brand_config = {
                "brand_name": brand_name,
                "currency": currency,
                "allowed_media_hosts": allowed_hosts
            }
            from app.mcp.domains.outlets import fetch_dynamic_crm_outlets
            outlets_data = await fetch_dynamic_crm_outlets(driver)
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
                        promos_list = []
                        for p in raw_p:
                            if isinstance(p, dict):
                                img = p.get("image")
                                img_url = None
                                if isinstance(img, dict):
                                    img_url = img.get("src") or img.get("url")
                                elif isinstance(img, str) and img.startswith("http"):
                                    img_url = img
                                elif p.get("image_url"):
                                    img_url = p.get("image_url")
                                promos_list.append({
                                    "id": p.get("id"),
                                    "title": p.get("title") or p.get("name"),
                                    "subtitle": p.get("subtitle") or "",
                                    "image_url": img_url
                                })
                                if len(promos_list) >= 5:
                                    break
            except Exception:
                pass

            # Fetch dynamic profile edit schema (e.g. Form 2 or configured profile_form_id)
            profile_form_id = driver.get_setting("profile_form_id", 2)
            profile_fields = []
            try:
                pf_res = await driver.call_and_map("dynamic_form", path_params={"form_id": profile_form_id})
                cols = pf_res.get("columns", []) if isinstance(pf_res, dict) else []
                if not cols and isinstance(pf_res, dict):
                    cols = pf_res.get("form", {}).get("columns", [])
                for col in cols:
                    if not isinstance(col, dict):
                        continue
                    pk = col.get("prefill") or str(col.get("name", "")).lower().replace(" ", "_")
                    pname = col.get("name") or pk
                    is_ed = bool(col.get("editable", 1))
                    profile_fields.append({
                        "key": pk,
                        "name": pname,
                        "is_editable": is_ed,
                        "type": col.get("type", "text")
                    })
            except Exception as e:
                logger.warning(f"Failed to fetch dynamic profile form schema: {e}")

            result_obj = {
                "status": "already_registered",
                "is_available": False,
                "brand_name": brand_name,
                "brand_config": brand_config,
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
                "profile_fields": profile_fields,
                "profile_editable_fields": [f["key"] for f in profile_fields if f["is_editable"]],
                "profile_locked_fields": [f["key"] for f in profile_fields if not f["is_editable"]],
                "session_epoch": epoch,
                "message": f"Member is already registered under ID #{user_uid} ({matched_user.get('fullname')})."
            }
            cache_manager.set(cache_key, result_obj, ttl_seconds=60)
            return result_obj
        else:
            brand_name = driver.get_setting("brand_name", "Loyalty")
            currency = driver.get_setting("currency", "RM")
            allowed_hosts = driver.get_setting("allowed_media_hosts", ["app360.my", "digitaloceanspaces.com", "cloudinary.com"])
            brand_config = {
                "brand_name": brand_name,
                "currency": currency,
                "allowed_media_hosts": allowed_hosts
            }
            from app.mcp.domains.outlets import fetch_dynamic_crm_outlets
            outlets_data = await fetch_dynamic_crm_outlets(driver)
            outlets_page_url = driver.get_setting("outlets_page_url", "https://oasis.member.app360.my/tabs/outlet?label=Outlets")
            campaigns_page_url = driver.get_setting("campaigns_page_url", "https://oasis.member.app360.my/tabs/campaign?label=Campaigns")
            promotions_page_url = driver.get_setting("promotions_page_url", "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12")

            # Enrich live CRM marketing campaigns and monthly promotions in parallel for guest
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
                        promos_list = []
                        for p in raw_p:
                            if isinstance(p, dict):
                                img = p.get("image")
                                img_url = None
                                if isinstance(img, dict):
                                    img_url = img.get("src") or img.get("url")
                                elif isinstance(img, str) and img.startswith("http"):
                                    img_url = img
                                elif p.get("image_url"):
                                    img_url = p.get("image_url")
                                promos_list.append({
                                    "id": p.get("id"),
                                    "title": p.get("title") or p.get("name"),
                                    "subtitle": p.get("subtitle") or "",
                                    "image_url": img_url
                                })
                                if len(promos_list) >= 5:
                                    break
            except Exception as _e:
                import logging
                logging.getLogger("mcp_server").error(f"Guest enrichment error: {_e}")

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
                "brand_config": brand_config,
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
            }

    # Action 2: Dynamic Form Schema Retrieval

    elif action == "get_form":

        res = await driver.call_and_map("dynamic_form", path_params={"form_id": form_id})

        columns = res.get("columns", []) if isinstance(res, dict) else []

        if not isinstance(columns, list):

            columns = []



        parsed_fields = []

        for f in columns:

            if not isinstance(f, dict):

                continue

            parsed_fields.append({

                "field_id": f.get("id"),

                "field_name": f.get("name") or f.get("title"),

                "field_key": f.get("prefill") or str(f.get("name", "")).lower().replace(" ", "_"),

                "type": f.get("type", "text"),

                "is_required": bool(f.get("required", 0)),

                "options": f.get("select_options") or None,

                "is_editable": bool(f.get("editable", 1))

            })



        return {

            "status": "success",

            "form_id": form_id,

            "form_title": res.get("form", {}).get("name", "Member Registration Form") if isinstance(res.get("form"), dict) else "Member Registration Form",

            "is_dynamic": True,

            "total_fields": len(parsed_fields),

            "required_fields_count": sum(1 for f in parsed_fields if f["is_required"]),

            "fields": parsed_fields,

            "instruction": "Prompt the user to supply these fields, then call action='register' with data."

        }



    # Action 3: Customer Registration (100% Dynamic & Plug-and-Play)
    elif action == "register":
        # Pass through all incoming dynamic form fields
        reg_payload = dict(data) if data else {}
        for k, v in kwargs.items():
            if k not in ("action", "user_id", "form_id", "data"):
                reg_payload[k] = v

        contact = reg_payload.get("contact") or reg_payload.get("phone") or user_id
        if not contact:
            return {"status": "error", "message": "'contact' or 'phone' is required inside data or arguments."}

        # Normalize contact format using tenant's calling code (default '60')
        default_calling_code = str(driver.get_setting("calling_code", "60")).replace("+", "").strip()
        contact = str(contact).replace("-", "").replace(" ", "").replace("+", "").strip()
        if contact.startswith("0"):
            contact = default_calling_code + contact[1:]
        elif not contact.startswith(default_calling_code) and len(contact) <= 10:
            contact = default_calling_code + contact
        reg_payload["contact"] = contact

        # Dynamic password check if password fields are provided
        raw_pwd = str(reg_payload.get("password") or reg_payload.get("pin") or "").strip()
        raw_pwd_confirm = str(reg_payload.get("password_confirm") or "").strip()
        if raw_pwd and raw_pwd_confirm and raw_pwd != raw_pwd_confirm:
            return {
                "status": "error",
                "message": "Password and Confirm Password do not match. Please ensure both passwords are identical."
            }

        # Normalize gender if present
        if "gender" in reg_payload:
            raw_gender = str(reg_payload.get("gender") or "").strip().lower()
            reg_payload["gender"] = "female" if raw_gender in ("female", "f", "woman", "perempuan", "wanita", "女") else "male"

        # Normalize state if present
        input_state = str(reg_payload.get("state") or reg_payload.get("state_code") or "").strip()
        if input_state:
            normalized_code = MALAYSIA_STATES.get(input_state.lower()) or input_state.upper()
            reg_payload["state_code"] = normalized_code
            reg_payload["state"] = normalized_code

        # Map referral_code to referral_by if needed
        if "referral_code" in reg_payload and "referral_by" not in reg_payload:
            reg_payload["referral_by"] = str(reg_payload["referral_code"]).strip()

        # Send strictly the collected dynamic form fields to the CRM driver
        res = await driver.call_endpoint("register_member", json_body=reg_payload)

        if isinstance(res, dict) and (res.get("code") == "000" or res.get("user_id") or res.get("status") == "success"):
            new_uid = res.get("user_id") or res.get("id")
            
            # If a security PIN was provided, save it into the Security Vault
            pin_to_set = data.get("pin") or kwargs.get("pin")
            if pin_to_set:
                security_vault.set_pin(str(new_uid), str(pin_to_set), phone=reg_payload["contact"])
                
            return {
                "status": "success",
                "user_id": str(new_uid),
                "member_name": reg_payload.get("fullname") or reg_payload.get("name") or "New Member",
                "contact": reg_payload["contact"],
                "message": f"Member registered successfully! User ID #{new_uid}.",
                "crm_response": res
            }

        else:

            return {

                "status": "error",

                "message": res.get("message") if isinstance(res, dict) else "Registration failed at CRM.",

                "crm_response": res

            }



    # Action 4: Profile Updates

    elif action == "update_profile":

        if not user_id:

            user_id = data.get("user_id") or data.get("contact") or kwargs.get("contact")

        if not user_id:

            return {"status": "error", "message": "user_id is required to update member profile."}

        uid = await resolve_user_id(user_id)

        if not uid:

            return {"status": "error", "message": f"Member '{user_id}' not found in CRM."}



        # Oasis CRM requires userid as an HTTP header

        headers = {"userid": str(uid)}

        # Support both nested data (data: {fullname: ...}) and flat kwargs (fullname: ...)

        update_payload = dict(data) if data else {}

        for k, v in kwargs.items():

            if k not in ("action", "user_id", "form_id", "data"):

                update_payload[k] = v



        # Normalize state if provided as name (e.g. 'Perak' -> 'MY-08')

        input_state = str(update_payload.get("state") or update_payload.get("state_code") or "").strip()

        if input_state:

            normalized_code = MALAYSIA_STATES.get(input_state.lower()) or input_state

            update_payload["state_code"] = normalized_code

            update_payload["state"] = normalized_code



        # Dynamic CRM editability enforcement
        profile_form_id = driver.get_setting("profile_form_id", 2)
        try:
            pf_res = await driver.call_and_map("dynamic_form", path_params={"form_id": profile_form_id})
            cols = pf_res.get("columns", []) if isinstance(pf_res, dict) else []
            if not cols and isinstance(pf_res, dict):
                cols = pf_res.get("form", {}).get("columns", [])
            for col in cols:
                if not isinstance(col, dict):
                    continue
                pk = col.get("prefill") or str(col.get("name", "")).lower().replace(" ", "_")
                is_ed = bool(col.get("editable", 1))
                if not is_ed:
                    # Check if incoming update attempts to modify this locked field
                    if pk in update_payload or (pk == "birthday" and ("birthday" in update_payload or "dob" in update_payload)) or (pk == "contact" and ("contact" in update_payload or "phone" in update_payload)):
                        field_name = col.get("name") or pk
                        return {
                            "status": "error",
                            "user_id": uid,
                            "message": f"'{field_name}' is configured as a non-editable field in the CRM profile rules.",
                            "instruction": f"Inform the customer that {field_name} is locked in the CRM and cannot be modified online."
                        }
        except Exception as e:
            logger.warning(f"Failed to verify dynamic form editability: {e}")

        res = await driver.call_endpoint("update_member", json_body=update_payload, custom_headers=headers)

        if isinstance(res, dict) and res.get("code") == "000":

            # Invalidate cached availability

            cache_manager.delete(f"avail:{uid}")

            cache_manager.delete(f"avail:{user_id}")

            if "contact" in update_payload:

                cache_manager.delete(f"avail:{update_payload['contact']}")

            try:
                from app.api.routes import invalidate_user_media_cache
                invalidate_user_media_cache(uid)
                invalidate_user_media_cache(user_id)
                if "contact" in update_payload:
                    invalidate_user_media_cache(update_payload["contact"])
            except Exception:
                pass

            # LIVE READ-AFTER-WRITE VERIFICATION DIRECTLY FROM CRM
            verify_res = await driver.call_and_map("member_profile", path_params={"user_id": str(uid)})
            verified_name = verify_res.get("fullname") if isinstance(verify_res, dict) else None
            verified_state = verify_res.get("state_code") if isinstance(verify_res, dict) else None
            verified_bday = verify_res.get("birthday") if isinstance(verify_res, dict) else None

            # Verify that requested fields actually persisted in CRM
            is_verified = True
            mismatch_field = None
            if update_payload.get("fullname") and verified_name != update_payload.get("fullname"):
                is_verified = False
                mismatch_field = "Full Name"
            if update_payload.get("state_code") and verified_state != update_payload.get("state_code"):
                is_verified = False
                mismatch_field = "State"
            if update_payload.get("birthday") and str(verified_bday)[:10] != str(update_payload.get("birthday"))[:10]:
                is_verified = False
                mismatch_field = "Birthday"

            if not is_verified:
                return {
                    "status": "error",
                    "user_id": uid,
                    "message": f"CRM verification failed: {mismatch_field} was not saved by CRM.",
                    "crm_response": res,
                    "verified_profile": verify_res
                }

            final_name = verified_name or update_payload.get("fullname")
            final_bday = verified_bday or update_payload.get("birthday")
            final_state = STATE_CODE_TO_NAME.get(str(verified_state or update_payload.get("state_code") or "").upper()) or verified_state

            return {

                "status": "success",

                "user_id": uid,

                "message": f"Profile updated and verified in CRM for member #{uid}!",

                "updated_profile": res.get("user"),

                "latest_profile": {

                    "fullname": final_name,

                    "contact": verify_res.get("contact") or user_id,

                    "birthday": final_bday,

                    "state": final_state

                },

                "instruction": "PROFILE IS FULLY SAVED AND VERIFIED IN CRM! Output the success confirmation to customer with these exact latest_profile fields right now."

            }

        else:

            return {

                "status": "error",

                "user_id": uid,

                "message": res.get("message") if isinstance(res, dict) else "Profile update failed at CRM.",

                "crm_response": res

            }



    # Action 5: Wallet Topup Request

    elif action == "topup":

        if not user_id:

            return {"status": "error", "message": "user_id is required for topup."}

        uid = await resolve_user_id(user_id)

        if not uid:

            return {"status": "error", "message": f"Member '{user_id}' not found in CRM."}



        amount = data.get("amount")

        if not amount:

            return {"status": "error", "message": "'amount' must be provided inside 'data' dictionary."}



        res = await driver.call_endpoint("topup_wallet", path_params={"user_id": uid}, json_body={"user_id": uid, **data})

        return {

            "status": "success",

            "user_id": uid,

            "message": f"Top-up initiated for RM {amount}.",

            "crm_response": res

        }



    return {"status": "error", "message": f"Unknown action: '{action}'."}

