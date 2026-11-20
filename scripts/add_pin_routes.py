with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

pin_routes = '''

# -----------------------------------------------------------------------------
# Security PIN Vault Endpoints
# -----------------------------------------------------------------------------
@router.post("/api/v2/security/set_pin")
async def api_set_pin(request: Request):
    """Sets a 4 to 6 digit security PIN for a member."""
    body = await request.json() if request.method == "POST" else {}
    user_id = str(body.get("user_id") or "").strip()
    phone = str(body.get("phone") or body.get("contact") or "").strip()
    pin = str(body.get("pin") or "").strip()

    if not user_id:
        if phone:
            user_id = await resolve_user_id(phone)
    if not user_id:
        return {"status": "error", "message": "user_id or phone is required"}

    from app.core.security_vault import security_vault
    res = security_vault.set_pin(user_id=str(user_id), pin=str(pin), phone=phone)
    return res


@router.post("/api/v2/security/verify_pin")
async def api_verify_pin(request: Request):
    """Verifies a member's security PIN with anti-brute-force lockouts."""
    body = await request.json() if request.method == "POST" else {}
    user_id = str(body.get("user_id") or "").strip()
    phone = str(body.get("phone") or body.get("contact") or "").strip()
    pin = str(body.get("pin") or "").strip()

    if not user_id:
        if phone:
            user_id = await resolve_user_id(phone)
    if not user_id:
        return {"status": "error", "message": "user_id or phone is required"}

    from app.core.security_vault import security_vault
    res = security_vault.verify_pin(user_id=str(user_id), pin=str(pin))
    return res
'''

if "/api/v2/security/set_pin" not in text:
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'a', encoding='utf-8') as f:
        f.write(pin_routes)
    print("Added PIN vault routes to routes.py!")
else:
    print("PIN routes already exist")
