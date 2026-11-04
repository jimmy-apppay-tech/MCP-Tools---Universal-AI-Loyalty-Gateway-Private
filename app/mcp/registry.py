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

# Aggregated 9 Enterprise Tool Schemas
CONSOLIDATED_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    member_profile.SCHEMA,
    ledger_history.SCHEMA,
    vouchers.SCHEMA_LIST_VOUCHERS,
    vouchers.SCHEMA_MANAGE_REDEMPTION,
    marketing.SCHEMA,
    loyalty_rules.SCHEMA,
    outlets.SCHEMA,
    account_lifecycle.SCHEMA,
    skill_loader.SCHEMA,
]

# Dispatcher mapping for instantaneous routing without nested layers
TOOL_DISPATCH_MAP = {
    "get_member_profile": member_profile.execute,
    "get_member_history": ledger_history.execute,
    "list_available_vouchers": vouchers.execute_list_vouchers,
    "manage_voucher_redemption": vouchers.execute_redemption,
    "explore_offers_and_faq": marketing.execute,
    "get_program_rules_and_tiers": loyalty_rules.execute,
    "lookup_outlets": outlets.execute,
    "manage_member_account": account_lifecycle.execute,
    "get_skill_guide": skill_loader.execute,
}

async def execute_consolidated_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute any tool directly via registry dispatch table."""
    handler = TOOL_DISPATCH_MAP.get(tool_name)
    if not handler:
        raise ValueError(f"Unknown tool: '{tool_name}'. Registered tools: {list(TOOL_DISPATCH_MAP.keys())}")
    return await handler(**arguments)
