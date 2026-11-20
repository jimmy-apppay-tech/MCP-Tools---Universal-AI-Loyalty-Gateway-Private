with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

endpoint_code = '''

@router.post("/api/v2/identity/link_alias")
async def link_identity_alias(request: Request):
    """
    Identity Link Mapping API:
    Associates an incoming sender phone (e.g. WhatsApp number) with a registered CRM member phone.
    Once linked, queries from sender_phone automatically resolve to member_phone.
    """
    body = await request.json() if request.method == "POST" else {}
    sender_phone = str(body.get("sender_phone") or body.get("senderPhone") or "").strip()
    target_phone = str(body.get("target_phone") or body.get("targetPhone") or body.get("registered_phone") or "").strip()
    action = str(body.get("action") or "link").lower()

    if not sender_phone:
        return {"status": "error", "message": "sender_phone is required"}

    if action == "unlink":
        cache_manager.remove_phone_alias(sender_phone)
        return {"status": "success", "message": f"Unlinked alias for {sender_phone}"}

    if not target_phone:
        return {"status": "error", "message": "target_phone is required to link alias"}

    cache_manager.set_phone_alias(sender_phone, target_phone)
    return {
        "status": "success",
        "sender_phone": sender_phone,
        "linked_to": target_phone,
        "message": f"Successfully mapped {sender_phone} -> {target_phone}"
    }


@router.get("/api/v2/identity/get_alias/{sender_phone}")
async def get_identity_alias(sender_phone: str):
    """Retrieve the linked member phone for a given sender phone."""
    alias = cache_manager.get_phone_alias(sender_phone)
    return {
        "sender_phone": sender_phone,
        "linked_to": alias,
        "is_linked": bool(alias)
    }
'''

text = text + endpoint_code

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Added identity link endpoints to routes.py!')
