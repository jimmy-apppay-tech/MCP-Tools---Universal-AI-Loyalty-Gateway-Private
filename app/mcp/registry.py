"""
Central MCP Tool Registry.
Exposes the 15 Ideal MCP Tools while keeping all legacy tool names as backward-compatible aliases.
"""

from typing import Dict, Any, List

import app.mcp.domains.member_profile as member_profile
import app.mcp.domains.ledger_history as ledger_history
import app.mcp.domains.vouchers as vouchers
import app.mcp.domains.marketing as marketing
import app.mcp.domains.loyalty_rules as loyalty_rules
import app.mcp.domains.outlets as outlets
import app.mcp.domains.account_lifecycle as account_lifecycle
import app.mcp.domains.skill_loader as skill_loader
import app.mcp.domains.support as support
import app.mcp.domains.forms as forms


# Wrapper handlers for split tools
async def _exec_points_tx(**kwargs):
    kwargs["type"] = "points"
    return await ledger_history.execute(**kwargs)


async def _exec_spend_tx(**kwargs):
    kwargs["type"] = "spend"
    return await ledger_history.execute(**kwargs)


async def _exec_member_status(**kwargs):
    kwargs["action"] = "check_availability"
    return await account_lifecycle.execute(**kwargs)


async def _exec_form_schema(**kwargs):
    kwargs["action"] = "get_form"
    return await account_lifecycle.execute(**kwargs)


async def _exec_member_register(**kwargs):
    kwargs["action"] = "register"
    return await account_lifecycle.execute(**kwargs)


async def _exec_member_update_profile(**kwargs):
    kwargs["action"] = "update_profile"
    return await account_lifecycle.execute(**kwargs)


async def _exec_admin_meta_flow(**kwargs):
    return await account_lifecycle.execute(**kwargs)


def _schema(name: str, description: str, properties: Dict[str, Any], required: List[str] = None) -> Dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required or [],
        },
    }


_USER_ID_PROP = {"type": "string", "description": "CRM user ID or phone number"}

CONSOLIDATED_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    member_profile.SCHEMA,
    _schema(
        "member_points_transaction",
        "Get member points history.",
        {"user_id": _USER_ID_PROP, "limit": {"type": "integer"}, "offset": {"type": "integer"}},
        ["user_id"],
    ),
    _schema(
        "member_transaction_history",
        "Get member purchase receipts & spend history.",
        {"user_id": _USER_ID_PROP, "limit": {"type": "integer"}, "offset": {"type": "integer"}},
        ["user_id"],
    ),
    _schema(
        "member_status",
        "Check if a phone number is already registered or available.",
        {"user_id": _USER_ID_PROP},
        ["user_id"],
    ),
    _schema(
        "form_schema",
        "Get dynamic registration or profile form fields.",
        {"form_id": {"type": "integer"}},
    ),
    _schema(
        "member_register",
        "Register a new member.",
        {"data": {"type": "object"}, "idempotency_key": {"type": "string"}},
        ["data"],
    ),
    _schema(
        "member_update_profile",
        "Update an existing member's profile (requires Verified Session).",
        {"user_id": _USER_ID_PROP, "data": {"type": "object"}},
        ["user_id", "data"],
    ),
    _schema(
        "voucher_wallet",
        "List vouchers the member already owns in their wallet.",
        {"user_id": _USER_ID_PROP, "status": {"type": "string", "enum": ["active", "used", "all"]}},
        ["user_id"],
    ),
    _schema(
        "voucher_list",
        "List rewards available to claim with points, or check point cost.",
        {
            "user_id": _USER_ID_PROP,
            "action": {"type": "string", "enum": ["list_redeemable", "quote"]},
            "voucher_or_campaign_id": {"type": "string"},
        },
        ["user_id", "action"],
    ),
    _schema(
        "voucher_pass",
        "Generate a cashier QR or 15-minute barcode to use an owned voucher (requires Verified Session).",
        {
            "user_id": _USER_ID_PROP,
            "action": {"type": "string", "enum": ["show_pass", "barcode"]},
            "voucher_or_campaign_id": {"type": "string"},
            "password": {"type": "string", "description": "Deprecated: use Verified Session"},
        },
        ["user_id", "action", "voucher_or_campaign_id"],
    ),
    _schema(
        "reward_claim",
        "Spend points or stamps to claim a reward into the member's wallet (requires Verified Session).",
        {
            "user_id": _USER_ID_PROP,
            "action": {"type": "string", "enum": ["claim", "claim_stamp"]},
            "voucher_or_campaign_id": {"type": "string"},
            "reward_amount": {"type": "integer"},
            "idempotency_key": {"type": "string"},
            "password": {"type": "string", "description": "Deprecated: use Verified Session"},
        },
        ["user_id", "action", "voucher_or_campaign_id"],
    ),
    _schema("member_tier_list", "Get membership tier rules and earn/rebate rates.", {}),
    _schema(
        "outlet_list",
        "Search store locations, hours, phone numbers, and map links.",
        {"state_or_city": {"type": "string"}, "keyword": {"type": "string"}},
    ),
    _schema(
        "marketing_info",
        "Get active promotions, campaigns, banners, and info pages.",
        {
            "category": {"type": "string", "enum": ["all", "campaigns", "promotions", "banners", "deals", "info"]},
            "campaign_id": {"type": "string"},
            "limit": {"type": "integer"},
        },
    ),
    _schema(
        "admin_meta_flow",
        "Compile or sync WhatsApp Meta Flows (Admin Only).",
        {"action": {"type": "string", "enum": ["compile_meta_flow", "sync_meta_flow"]}, "form_id": {"type": "integer"}},
        ["action"],
    ),
]

TOOL_DISPATCH_MAP = {
    # 15 Ideal MCP Tools
    "member_profile": member_profile.execute,
    "member_points_transaction": _exec_points_tx,
    "member_transaction_history": _exec_spend_tx,
    "member_status": _exec_member_status,
    "form_schema": _exec_form_schema,
    "member_register": _exec_member_register,
    "member_update_profile": _exec_member_update_profile,
    "voucher_wallet": vouchers.execute_list_vouchers,
    "voucher_list": vouchers.execute_redemption,
    "voucher_pass": vouchers.execute_redemption,
    "reward_claim": vouchers.execute_redemption,
    "member_tier_list": loyalty_rules.execute,
    "outlet_list": outlets.execute,
    "marketing_info": marketing.execute,
    "admin_meta_flow": _exec_admin_meta_flow,

    # Backward Compatibility Aliases
    "member_get_profile": member_profile.execute,
    "get_member_profile": member_profile.execute,
    "member_get_history": ledger_history.execute,
    "get_member_history": ledger_history.execute,
    "member_manage_account": account_lifecycle.execute,
    "manage_member_account": account_lifecycle.execute,
    "voucher_list_available": vouchers.execute_list_vouchers,
    "list_available_vouchers": vouchers.execute_list_vouchers,
    "voucher_claim_or_redeem": vouchers.execute_redemption,
    "manage_voucher_redemption": vouchers.execute_redemption,
    "loyalty_get_rules_and_tiers": loyalty_rules.execute,
    "get_program_rules_and_tiers": loyalty_rules.execute,
    "store_list_outlets": outlets.execute,
    "lookup_outlets": outlets.execute,
    "marketing_get_promos_and_faq": marketing.execute,
    "explore_offers_and_faq": marketing.execute,
    "marketing_send_notification": marketing.execute_send_notification,
    "support_submit_ticket_or_feedback": support.execute,
    "submit_feedback": support.execute,
    "agent_get_skill_guide": skill_loader.execute,
    "get_skill_guide": skill_loader.execute,
    "form_handle_conversation": forms.execute,
    "handle_dynamic_form": forms.execute,
}


async def execute_consolidated_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute any tool directly via registry dispatch table."""
    handler = TOOL_DISPATCH_MAP.get(tool_name)
    if not handler:
        raise ValueError(f"Unknown tool: '{tool_name}'. Registered tools: {list(TOOL_DISPATCH_MAP.keys())}")
    return await handler(**arguments)
