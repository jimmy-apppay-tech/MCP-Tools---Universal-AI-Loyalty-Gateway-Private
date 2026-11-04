import asyncio, json, os
import sys

base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
os.chdir(base_dir)
sys.path.insert(0, base_dir)

from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id
from app.mcp.domains.member_profile import execute as get_profile
from app.mcp.domains.outlets import execute as get_outlets
from app.mcp.domains.account_lifecycle import execute as account_action

async def test():
    driver = tenant_manager.get_driver()
    
    # 1. Inspect Profile & Card
    print("=== ISSUE 1: PROFILE & CARD ===")
    uid = await resolve_user_id('60175704922')
    print("Resolved UID:", uid)
    raw_prof = await driver.call_endpoint('member_profile', path_params={'user_id': uid})
    print("RAW PROFILE KEYS:", list(raw_prof.keys()))
    print("PROFILE STATUS / EXPIRY FIELDS:", {k: v for k, v in raw_prof.items() if any(w in k.lower() for w in ['card', 'status', 'expire', 'valid', 'tier', 'date'])})
    
    raw_card = await driver.call_endpoint('member_card', path_params={'user_id': uid})
    print("RAW CARD RESPONSE:", raw_card)
    
    prof_tool_res = await get_profile('60175704922')
    print("CURRENT get_member_profile OUTPUT:", {k: v for k, v in prof_tool_res.items() if 'card' in k or 'valid' in k or 'status' in k})

    # 4. Outlets
    print("\n=== ISSUE 4: OUTLETS ===")
    outlets_res = await get_outlets(user_id='60175704922')
    print("OUTLETS TOOL OUTPUT:", outlets_res)

    # 3. Update Profile
    print("\n=== ISSUE 3: UPDATE PROFILE ===")
    update_res = await account_action('update_profile', user_id='60175704922', data={'fullname': 'Jimmy Green Updated'})
    print("UPDATE PROFILE OUTPUT:", update_res)

if __name__ == "__main__":
    asyncio.run(test())
