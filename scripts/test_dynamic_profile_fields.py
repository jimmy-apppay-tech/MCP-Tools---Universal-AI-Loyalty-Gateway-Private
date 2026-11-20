import sys, os
sys.path.insert(0, os.path.abspath('.'))
import asyncio
from app.services.tenant_manager import tenant_manager

async def test_form():
    driver = tenant_manager.get_driver()
    profile_form_id = driver.get_setting("profile_form_id", 2)
    pf_res = await driver.call_and_map("dynamic_form", path_params={"form_id": profile_form_id})
    cols = pf_res.get("columns", []) if isinstance(pf_res, dict) else []
    if not cols and isinstance(pf_res, dict):
        cols = pf_res.get("form", {}).get("columns", [])
        
    profile_fields = []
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
        
    print(f"Extracted {len(profile_fields)} fields from Form #{profile_form_id}:")
    for f in profile_fields:
        print(f"  {f['name']} ({f['key']}): is_editable = {f['is_editable']}")

asyncio.run(test_form())
