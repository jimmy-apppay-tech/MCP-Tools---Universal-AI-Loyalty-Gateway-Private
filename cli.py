"""
CLI Developer & Operational Verification Suite.
Run:
  python cli.py verify-crm [config_path] [user_id]
  python cli.py view-audit [limit]
  python cli.py generate-config <swagger_or_curl_file> [output_yaml]
"""

import sys
import os
import asyncio
import time
import json
import yaml

# Set UTF-8 encoding for standard output on Windows
sys.stdout.reconfigure(encoding='utf-8')

from app.services.universal_crm_driver import UniversalCRMDriver
from app.core.audit_ledger import audit_ledger

async def verify_crm(config_path: str = "config/crm/app360.yaml", test_user: str = "11410"):
    print("=" * 70)
    print(" [*] UNIVERSAL CRM GATEWAY OPERATIONAL VERIFIER")
    print("=" * 70)
    print(f"Loading Configuration : {config_path}")
    print(f"Test Member Identifier: {test_user}\n")

    if not os.path.exists(config_path):
        print(f"[FAIL] Configuration file not found: {config_path}")
        return

    driver = UniversalCRMDriver(config_path=config_path)
    print(f"Connected Provider    : {driver.provider.get('name')}")
    print(f"Target Base URL       : {driver.base_url}")
    print(f"Auth Type             : {driver.provider.get('auth', {}).get('type')}\n")
    print("-" * 70)

    checks = [
        ("Member Profile (Tool 1)", "member_profile", {"user_id": test_user}),
        ("Points Ledger (Tool 2)", "point_history", {"user_id": test_user}),
        ("Voucher Wallet (Tool 3)", "user_vouchers", {"user_id": test_user}),
        ("Hero Banners (Tool 5)", "banners", {}),
        ("Support FAQ (Tool 5)", "faq_and_info", {}),
        ("VIP Tiers (Tool 6)", "tiers", {}),
        ("Store Outlets (Tool 7)", "outlets", {}),
        ("Dynamic Form (Tool 8)", "dynamic_form", {"form_id": 1}),
    ]

    passed = 0
    total = len(checks)

    for label, ep_key, params in checks:
        t0 = time.time()
        try:
            res = await driver.call_endpoint(ep_key, path_params=params)
            elapsed = round((time.time() - t0) * 1000, 1)
            is_success = isinstance(res, (dict, list)) and res.get("status") != "error"
            if is_success:
                sample = f"Keys: {list(res.keys())[:3]}" if isinstance(res, dict) else f"Items: {len(res)}"
                print(f" [PASS] {label:<28} | {elapsed:>5}ms | {sample}")
                passed += 1
            else:
                print(f" [FAIL] {label:<28} | {elapsed:>5}ms | Err: {str(res.get('message', 'Failed'))[:35]}")
        except Exception as e:
            elapsed = round((time.time() - t0) * 1000, 1)
            print(f" [FAIL] {label:<28} | {elapsed:>5}ms | Exception: {str(e)[:35]}")

    print("-" * 70)
    score_pct = round((passed / total) * 100)
    print(f"VERIFICATION RESULT: {passed}/{total} Passed ({score_pct}% Ready)")
    if score_pct == 100:
        print("[SUCCESS] ALL SYSTEMS OPERATIONAL - READY FOR PRODUCTION DEPLOYMENT")
    else:
        print("[WARNING] SOME ENDPOINTS REQUIRE MAPPING ADJUSTMENTS IN YOUR YAML")
    print("=" * 70)

async def view_audit(limit: int = 15):
    print("=" * 70)
    print(" [*] RECENT MCP AUDIT & COMPLIANCE LOGS")
    print("=" * 70)
    logs = await audit_ledger.query_logs(limit=limit)
    if not logs:
        print("No audit entries recorded yet.")
        return
    for r in logs:
        ts = r.get("timestamp", "")[:19]
        tid = r.get("tenant_id", "default")
        tool = r.get("tool_name", "")
        uid = r.get("user_id", "")
        status = r.get("status", "")
        ms = r.get("execution_time_ms", 0)
        print(f"[{ts}] Tenant: {tid:<7} | Tool: {tool:<25} | User: {uid:<6} | {status} ({ms}ms)")
    print("=" * 70)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python cli.py verify-crm [config_path] [user_id]")
        print("  python cli.py view-audit [limit]")
        print("  python cli.py generate-config <doc_file> [output_yaml]")
        sys.exit(0)

    cmd = sys.argv[1].lower()

    if cmd == "verify-crm":
        cfg = sys.argv[2] if len(sys.argv) > 2 else "config/crm/app360.yaml"
        user = sys.argv[3] if len(sys.argv) > 3 else "11410"
        asyncio.run(verify_crm(cfg, user))
    elif cmd == "view-audit":
        lim = int(sys.argv[2]) if len(sys.argv) > 2 else 15
        asyncio.run(view_audit(lim))
    elif cmd == "generate-config":
        if len(sys.argv) < 3:
            print("Provide the doc file path, e.g. python cli.py generate-config docs.txt")
            sys.exit(1)
        from app.services.ai_auto_mapper import generate_crm_yaml
        doc_path = sys.argv[2]
        out_yaml = sys.argv[3] if len(sys.argv) > 3 else "config/crm/custom_crm.yaml"
        with open(doc_path, "r", encoding="utf-8") as f:
            generate_crm_yaml(f.read(), out_yaml)
    else:
        print(f"Unknown command: '{cmd}'. Available: verify-crm, view-audit, generate-config")
