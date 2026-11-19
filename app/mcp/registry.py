"""
Central MCP Tool Registry.
Aggregates all 8 domain tools into a clean, modular, easily extendable registry.
"""

from typing import Dict, Any, List

# Domain Tool Imports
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

# Aggregated 12 Enterprise Tool Schemas
CONSOLIDATED_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    member_profile.SCHEMA,
    ledger_history.SCHEMA,
    vouchers.SCHEMA_LIST_VOUCHERS,
    vouchers.SCHEMA_MANAGE_REDEMPTION,
    marketing.SCHEMA,
    marketing.SCHEMA_SEND_NOTIFICATION,
    loyalty_rules.SCHEMA,
    outlets.SCHEMA,
    account_lifecycle.SCHEMA,
    skill_loader.SCHEMA,
    support.SCHEMA,
    forms.SCHEMA,
]

# Dispatcher mapping: Supports BOTH the new Standard [domain]_[action] and legacy names for 100% backward compatibility
TOOL_DISPATCH_MAP = {
    # Standard [domain]_[action]
    "member_get_profile": member_profile.execute,
    "member_get_history": ledger_history.execute,
    "member_manage_account": account_lifecycle.execute,
    "voucher_list_available": vouchers.execute_list_vouchers,
    "voucher_claim_or_redeem": vouchers.execute_redemption,
    "loyalty_get_rules_and_tiers": loyalty_rules.execute,
    "store_list_outlets": outlets.execute,
    "marketing_get_promos_and_faq": marketing.execute,
    "marketing_send_notification": marketing.execute_send_notification,
    "support_submit_ticket_or_feedback": support.execute,
    "agent_get_skill_guide": skill_loader.execute,
    "form_handle_conversation": forms.execute,

    # Backward Compatibility Aliases (legacy names)
    "get_member_profile": member_profile.execute,
    "get_member_history": ledger_history.execute,
    "manage_member_account": account_lifecycle.execute,
    "list_available_vouchers": vouchers.execute_list_vouchers,
    "manage_voucher_redemption": vouchers.execute_redemption,
    "get_program_rules_and_tiers": loyalty_rules.execute,
    "lookup_outlets": outlets.execute,
    "explore_offers_and_faq": marketing.execute,
    "get_skill_guide": skill_loader.execute,
    "submit_feedback": support.execute,
    "handle_dynamic_form": forms.execute,
}

async def execute_consolidated_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute any tool directly via registry dispatch table."""
    handler = TOOL_DISPATCH_MAP.get(tool_name)
    if not handler:
        raise ValueError(f"Unknown tool: '{tool_name}'. Registered tools: {list(TOOL_DISPATCH_MAP.keys())}")
    return await handler(**arguments)
