"""
Domain Module: Points & Spend Transaction Ledgers (Tool #2)
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
"""

from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id

SCHEMA = {
    "name": "member_get_history",
    "description": "Retrieve audit history for a member. Supports points transactions ledger, purchase spend receipts & invoices, or combined ledger.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Member CRM User ID, phone number, or referral code"
            },
            "type": {
                "type": "string",
                "description": "Ledger type to audit: 'points' (credit/debit history), 'spend' (purchase invoices), or 'all'",
                "enum": ["points", "spend", "all"],
                "default": "all"
            },
            "limit": {
                "type": "integer",
                "description": "Number of records to retrieve (default: 5)",
                "default": 5
            },
            "offset": {
                "type": "integer",
                "description": "Pagination offset (default: 0)",
                "default": 0
            }
        },
        "required": ["user_id"]
    }
}

async def execute(user_id: Optional[str] = None, type: str = "all", limit: int = 5, offset: int = 0, **kwargs) -> Dict[str, Any]:
    if not user_id:
        return {"status": "error", "message": "user_id is required to fetch member history."}

    actual_uid = await resolve_user_id(user_id)
    if not actual_uid:
        return {"status": "not_found", "message": f"Member '{user_id}' not found in CRM."}

    driver = tenant_manager.get_driver()
    result = {"status": "success", "user_id": str(actual_uid), "history_type": type}

    # Points Ledger (paginate CRM pages so total/offset go beyond page 1's 20 items)
    if type in ("all", "points"):
        records = []
        last_pt_res = {}
        for _pg in range(1, 6):
            res_pt = await driver.call_and_map("point_history", path_params={"user_id": actual_uid}, query_params={"page": _pg})
            if isinstance(res_pt, dict):
                last_pt_res = res_pt
            pg_recs = res_pt.get("records", []) if isinstance(res_pt, dict) else []
            if not isinstance(pg_recs, list) or not pg_recs:
                break
            records.extend(pg_recs)
            if len(pg_recs) < 20:
                break
        
        trimmed_points = []
        for r in records[offset : offset + limit]:
            if not isinstance(r, dict):
                continue
            trimmed_points.append({
                "id": r.get("id"),
                "campaign": r.get("campaign_id") or r.get("remark") or "Store Purchase",
                "points": r.get("credit") if r.get("credit") is not None else (r.get("points") or r.get("amount") or 0),
                "type": r.get("type", "credit"),
                "status": r.get("status") or "active",
                "date": r.get("created_at") or r.get("date") or "Recent",
                "expiry": r.get("expired_at") or r.get("expiry_date") or ""
            })
        result["point_history"] = trimmed_points
        result["point_total"] = len(records)
        result["point_has_more"] = (offset + limit) < len(records)
        result["point_balance"] = int(last_pt_res.get("balance") or 0) if isinstance(last_pt_res, dict) else 0
        result["balance"] = result["point_balance"]

    # Purchase Receipts / Invoices (paginate CRM pages)
    if type in ("all", "spend"):
        txs = []
        for _pg in range(1, 6):
            res_tx = await driver.call_and_map("spend_history", path_params={"user_id": actual_uid}, query_params={"page": _pg})
            pg_txs = res_tx.get("records", []) if isinstance(res_tx, dict) else []
            if not isinstance(pg_txs, list) or not pg_txs:
                break
            txs.extend(pg_txs)
            if len(pg_txs) < 20:
                break

        trimmed_spend = []
        for t in txs[offset : offset + limit]:
            if not isinstance(t, dict):
                continue
            trimmed_spend.append({
                "invoice_no": t.get("invoice_no") or t.get("receipt_id") or t.get("id") or "INV",
                "message": t.get("message") or t.get("description") or "Transaction",
                "type": t.get("type") or "transaction",
                "status": t.get("status") or "",
                "amount": t.get("amount") or "",
                "total_amount": t.get("total_amount") or f"RM {t.get('total', t.get('amount', 0))}",
                "points_earned": t.get("points_earned") or t.get("point", 0),
                "payment_method": t.get("payment_method") or "Cash / Card",
                "date": t.get("date") or t.get("created_at") or "Recent"
            })
        result["spend_history"] = trimmed_spend
        result["spend_total"] = len(txs)
        result["spend_has_more"] = (offset + limit) < len(txs)

    return result
