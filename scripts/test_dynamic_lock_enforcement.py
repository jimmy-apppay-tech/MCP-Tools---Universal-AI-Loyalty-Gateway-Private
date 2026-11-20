import sys, os
sys.path.insert(0, os.path.abspath('.'))
import asyncio
from app.mcp.domains.account_lifecycle import execute

async def test():
    print("--- TEST 1: check_availability ---")
    res1 = await execute(action="check_availability", user_id="601130516004")
    print("Editable fields:", res1.get("profile_editable_fields"))
    print("Locked fields:", res1.get("profile_locked_fields"))
    print("Full profile_fields count:", len(res1.get("profile_fields", [])))

    print("\n--- TEST 2: update_profile for LOCKED field (birthday) ---")
    res2 = await execute(action="update_profile", user_id="601130516004", birthday="1999-01-01")
    print("Status:", res2.get("status"))
    print("Message:", res2.get("message"))

    print("\n--- TEST 3: update_profile for EDITABLE field (fullname) ---")
    res3 = await execute(action="update_profile", user_id="601130516004", fullname="Jimmy Diallo")
    print("Status:", res3.get("status"))
    print("Message:", res3.get("message"))

asyncio.run(test())
