"""
Audit & Compliance Ledger for Universal Loyalty Gateway.
Provides high-performance asynchronous SQLite logging of all MCP tool executions,
member point transactions, PIN checks, and tenant activity.
"""

import os
import json
import logging
import aiosqlite
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

logger = logging.getLogger("audit_ledger")
DB_PATH = os.path.join("data", "audit_ledger.db")

SCRUB_KEYS = {
    "password",
    "password_confirm",
    "pin",
    "token",
    "secret",
    "apikey",
    "api_key",
    "authorization",
    "birthday",
    "dob",
    "contact",
    "phone",
    "mobile",
}


def scrub_sensitive_data(value: Any) -> Any:
    """Recursively mask credentials and sensitive PII before persisting or logging."""
    if isinstance(value, dict):
        return {
            k: ("***" if str(k).strip().lower() in SCRUB_KEYS else scrub_sensitive_data(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [scrub_sensitive_data(item) for item in value]
    return value

class AuditLedger:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._initialized = False

    async def init_db(self):
        """Initialize SQLite audit tables."""
        if self._initialized:
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS mcp_audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    user_id TEXT,
                    client_source TEXT,
                    tool_name TEXT NOT NULL,
                    action TEXT,
                    arguments TEXT,
                    status TEXT NOT NULL,
                    execution_time_ms REAL,
                    ip_address TEXT,
                    details TEXT
                )
            """)
            await db.execute("CREATE INDEX IF NOT EXISTS idx_audit_user ON mcp_audit_logs(user_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_audit_tenant ON mcp_audit_logs(tenant_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_audit_tool ON mcp_audit_logs(tool_name)")
            await db.commit()
        self._initialized = True

    async def log_event(
        self,
        tenant_id: str = "oasis",
        user_id: Optional[str] = None,
        tool_name: str = "unknown",
        action: Optional[str] = None,
        arguments: Optional[Dict[str, Any]] = None,
        status: str = "success",
        execution_time_ms: float = 0.0,
        client_source: str = "api",
        ip_address: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """Append an audit entry into the secure ledger."""
        try:
            if not self._initialized:
                await self.init_db()

            now = datetime.now(timezone.utc).isoformat()
            args_json = json.dumps(scrub_sensitive_data(arguments or {}))
            details_json = json.dumps(scrub_sensitive_data(details or {}))

            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT INTO mcp_audit_logs (
                        timestamp, tenant_id, user_id, client_source, tool_name,
                        action, arguments, status, execution_time_ms, ip_address, details
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    now, tenant_id, str(user_id or ""), client_source, tool_name,
                    action or "", args_json, status, execution_time_ms, ip_address or "", details_json
                ))
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to record audit log: {e}")

    async def query_logs(self, tenant_id: Optional[str] = None, user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve recent audit logs for administrative inspection."""
        if not self._initialized:
            await self.init_db()

        query = "SELECT * FROM mcp_audit_logs"
        params = []
        conditions = []

        if tenant_id:
            conditions.append("tenant_id = ?")
            params.append(tenant_id)
        if user_id:
            conditions.append("user_id = ?")
            params.append(str(user_id))

        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        results = []
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                async for row in cursor:
                    results.append(dict(row))
        return results

# Singleton instance
audit_ledger = AuditLedger()
