# Antigravity Operating Rules & Guidelines

> **Enforcement**: These rules are strictly loaded and enforced on Antigravity in every turn across this project.

---

### 1. Master Documentation as Single Source of Truth
* **Rule**: Antigravity **MUST** always refer to [`Documentation/MCP_TOOLS_AND_PROMPTS_REFERENCE.md`](file:///c:/Users/user/Desktop/Work/Work%203%20-%20MCP%20Tools%20-%20Universal%20AI%20Loyalty%20Gateway/Documentation/MCP_TOOLS_AND_PROMPTS_REFERENCE.md) before making any modifications, tool additions, or routing changes.
* **No Straying from Architecture**: Do not invent new structures, hardcoded fallbacks, or extra tools that diverge from the master documentation.

### 2. Operational Discipline
1. **Always State the Plan First**: Before executing any code changes or modifying n8n nodes, clearly state the plan to the user in simple, layman's terms.
2. **Safe Read-Only Frontend Policy**: All CRM data lookups (outlets, banners, ads, promotions) must act strictly as standard read-only `GET` requests, exactly like a web/mobile frontend client.
3. **Zero-Cache on Outlets**: Never use long-lived in-memory RAM caching for outlets/stores. Always live-fetch so merchant updates in App360 reflect immediately.
4. **WhatsApp Hard Constraints**:
   - Interactive list menus must **never exceed 10 rows total** (to avoid Meta WhatsApp error `#131009`).
   - Ad/promo poster photos must always be sent as their own bubble **before** the interactive menu.
   - Outlets and promotions must be capped at a maximum of **3 cards**.
5. **Clean Workspace Policy**:
   - Never leave one-time scratch scripts (`deploy_*.py`, `temp_*.js`, `test_*.png`) in the root folder.
   - Keep the repository minimal, clean, and production-ready.
