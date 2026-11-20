with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update check_availability
target_check = '''    if action == "check_availability":

        phone_or_keyword = str(user_id or data.get("phone") or data.get("contact") or kwargs.get("contact") or "").strip()

        if not phone_or_keyword:

            return {"status": "error", "message": "user_id (phone number or email) is required to check availability."}'''

repl_check = '''    if action == "check_availability":

        phone_or_keyword = str(user_id or data.get("phone") or data.get("contact") or kwargs.get("contact") or "").strip()

        if not phone_or_keyword:

            return {"status": "error", "message": "user_id (phone number or email) is required to check availability."}

        # Identity Link Mapping: Check if incoming phone is an alias for a registered member account
        phone_alias = cache_manager.get_phone_alias(phone_or_keyword)
        if phone_alias and phone_alias != phone_or_keyword:
            logger.info(f"Identity Link: Resolved sender {phone_or_keyword} -> registered member {phone_alias}")
            phone_or_keyword = phone_alias'''

# 2. Update register
target_reg = '''            cache_manager.delete(f"avail:{reg_payload['contact']}")
            if new_uid:
                cache_manager.set(f"uid_map:{reg_payload['contact']}", str(new_uid), ttl_seconds=300)
            else:
                cache_manager.delete(f"uid_map:{reg_payload['contact']}")'''

repl_reg = '''            cache_manager.delete(f"avail:{reg_payload['contact']}")
            if new_uid:
                cache_manager.set(f"uid_map:{reg_payload['contact']}", str(new_uid), ttl_seconds=300)
            else:
                cache_manager.delete(f"uid_map:{reg_payload['contact']}")

            # Identity Link Mapping: If WhatsApp sender phone differs from registered contact, bind them!
            sender_phone = str(reg_payload.get("sender_phone") or reg_payload.get("senderPhone") or kwargs.get("sender_phone") or kwargs.get("senderPhone") or "").strip()
            if sender_phone and sender_phone != reg_payload["contact"]:
                clean_sender = sender_phone.replace("+", "").replace("-", "").replace(" ", "").strip()
                cache_manager.set_phone_alias(clean_sender, reg_payload["contact"])
                logger.info(f"Identity Link: Auto-linked sender {clean_sender} to newly registered member {reg_payload['contact']}")'''

assert target_check in text, "target_check not found"
assert target_reg in text, "target_reg not found"

text = text.replace(target_check, repl_check, 1)
text = text.replace(target_reg, repl_reg, 1)

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Successfully updated account_lifecycle.py!')
