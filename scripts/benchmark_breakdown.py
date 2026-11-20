import asyncio
import time
import os
import sys

# Ensure root is in path
sys.path.insert(0, os.path.abspath("."))

from app.services.tenant_manager import tenant_manager
from app.mcp.domains.outlets import fetch_dynamic_crm_outlets
from app.mcp.domains.account_lifecycle import _fetch_tenant_marketing_and_profile_schema

async def benchmark_breakdown():
    driver = tenant_manager.get_driver()
    uid = "11431"
    
    print("=== 1. Individual Sequential Member Calls ===")
    calls = [
        ("point_history", lambda: driver.call_and_map("point_history", path_params={"user_id": uid})),
        ("user_vouchers", lambda: driver.call_and_map("user_vouchers", path_params={"user_id": uid})),
        ("stamp_card", lambda: driver.call_and_map("stamp_card", query_params={"user_id": uid, "status": "available"})),
        ("member_profile", lambda: driver.call_and_map("member_profile", path_params={"user_id": uid})),
        ("spend_history", lambda: driver.call_and_map("spend_history", path_params={"user_id": uid})),
        ("member_card", lambda: driver.call_and_map("member_card", path_params={"user_id": uid})),
    ]
    for name, fn in calls:
        t0 = time.time()
        await fn()
        dur = (time.time() - t0) * 1000
        print(f"  {name}: {dur:.1f} ms")

    print("\n=== 2. Concurrent Member Calls ALONE ===")
    t0 = time.time()
    await asyncio.gather(*[fn() for _, fn in calls])
    dur_alone = (time.time() - t0) * 1000
    print(f"  Total gather (member only): {dur_alone:.1f} ms")

    print("\n=== 3. Concurrent Member Calls + Static Tasks ===")
    t0 = time.time()
    profile_form_id = driver.get_setting("profile_form_id", 2)
    tenant_outlets_task = fetch_dynamic_crm_outlets(driver)
    tenant_marketing_task = _fetch_tenant_marketing_and_profile_schema(driver, profile_form_id=profile_form_id)
    
    await asyncio.gather(
        *[fn() for _, fn in calls],
        tenant_outlets_task,
        tenant_marketing_task
    )
    dur_with_static = (time.time() - t0) * 1000
    print(f"  Total gather (member + static): {dur_with_static:.1f} ms")

if __name__ == "__main__":
    asyncio.run(benchmark_breakdown())
