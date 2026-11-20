import re

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Add has_pin and is_locked to check_availability result_obj
target = '"session_epoch": epoch,'
replacement = '''"has_pin": security_vault.has_pin(str(user_uid)),
                "is_locked": security_vault.is_locked(str(user_uid)).get("is_locked", False),
                "session_epoch": epoch,'''

if target in text:
    new_text = text.replace(target, replacement, 1)
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/mcp/domains/account_lifecycle.py', 'w', encoding='utf-8') as f:
        f.write(new_text)
    print("Successfully added has_pin to check_availability in account_lifecycle.py!")
else:
    print("Target not found in account_lifecycle.py")
