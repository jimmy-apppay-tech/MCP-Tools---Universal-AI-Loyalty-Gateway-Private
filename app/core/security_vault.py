"""
Security Vault Module.
Persistent SQLite storage for salted, cryptographic PIN verification with anti-brute-force lockout.
Works universally across any CRM without modifying CRM database schemas.
"""

import os
import sqlite3
import hashlib
import secrets
import hmac
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
DB_PATH = os.path.join(DB_DIR, "security.db")

class SecurityVault:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_security (
                    user_id TEXT PRIMARY KEY,
                    phone TEXT,
                    salt TEXT NOT NULL,
                    pin_hash TEXT NOT NULL,
                    failed_attempts INTEGER DEFAULT 0,
                    locked_until TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            # Schema migration: Add member_secret column for authentic POS scanner tokens
            try:
                conn.execute("ALTER TABLE user_security ADD COLUMN member_secret TEXT;")
            except sqlite3.OperationalError:
                pass
            conn.commit()

    def store_member_secret(self, user_id: str, member_secret: str, phone: Optional[str] = None) -> None:
        """Saves authentic App360 member secret obtained upon password login."""
        if not member_secret:
            return
        now_str = datetime.utcnow().isoformat()
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO user_security (user_id, phone, salt, pin_hash, member_secret, failed_attempts, locked_until, updated_at)
                VALUES (?, ?, '', '', ?, 0, NULL, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    member_secret = excluded.member_secret,
                    updated_at = excluded.updated_at;
            """, (str(user_id), str(phone or ""), str(member_secret), now_str))
            conn.commit()

    def get_member_secret(self, user_id: str) -> Optional[str]:
        """Retrieves stored App360 member signing secret (by user_id or phone)."""
        uid_str = str(user_id or "").strip()
        clean_p = uid_str.replace("+", "").replace("-", "").replace(" ", "")
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT member_secret FROM user_security 
                WHERE (user_id = ? OR phone = ? OR phone = ?) AND member_secret IS NOT NULL AND member_secret != ''
                ORDER BY updated_at DESC LIMIT 1
            """, (uid_str, uid_str, clean_p))
            row = cur.fetchone()
            if row and row["member_secret"]:
                return str(row["member_secret"])
        return None

    def _hash_pin(self, pin: str, salt: str) -> str:
        """Derives a secure PBKDF2 HMAC-SHA256 hash using 100,000 iterations."""
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            pin.encode("utf-8"),
            salt.encode("utf-8"),
            iterations=100000
        )
        return derived.hex()

    def has_pin(self, user_id: str) -> bool:
        """Checks if a user has already created a security PIN."""
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT user_id FROM user_security WHERE user_id = ?", (str(user_id),))
            return cur.fetchone() is not None

    def is_locked(self, user_id: str) -> Dict[str, Any]:
        """Checks if the account is currently locked out."""
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT failed_attempts, locked_until FROM user_security WHERE user_id = ?", (str(user_id),))
            row = cur.fetchone()
            if not row:
                return {"is_locked": False}

            locked_until = row["locked_until"]
            if locked_until:
                try:
                    lock_time = datetime.fromisoformat(locked_until)
                    if datetime.utcnow() < lock_time:
                        remaining_mins = max(1, int((lock_time - datetime.utcnow()).total_seconds() / 60))
                        return {
                            "is_locked": True,
                            "remaining_minutes": remaining_mins,
                            "locked_until": locked_until
                        }
                    else:
                        # Lock has expired, reset failed attempts
                        conn.execute("UPDATE user_security SET failed_attempts = 0, locked_until = NULL WHERE user_id = ?", (str(user_id),))
                        conn.commit()
                except Exception:
                    pass

            return {"is_locked": False}

    def set_pin(self, user_id: str, pin: str, phone: Optional[str] = None) -> Dict[str, Any]:
        """Sets or resets a member's 4 to 6 digit security PIN."""
        clean_pin = str(pin).strip()
        if not clean_pin.isdigit() or len(clean_pin) not in (4, 6):
            return {
                "status": "error",
                "message": "PIN must be exactly 4 or 6 digits."
            }

        salt = secrets.token_hex(16)
        pin_hash = self._hash_pin(clean_pin, salt)
        now_str = datetime.utcnow().isoformat()

        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO user_security (user_id, phone, salt, pin_hash, failed_attempts, locked_until, updated_at)
                VALUES (?, ?, ?, ?, 0, NULL, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    salt = excluded.salt,
                    pin_hash = excluded.pin_hash,
                    failed_attempts = 0,
                    locked_until = NULL,
                    updated_at = excluded.updated_at;
            """, (str(user_id), str(phone or ""), salt, pin_hash, now_str))
            conn.commit()

        return {
            "status": "success",
            "user_id": str(user_id),
            "message": "Security PIN has been successfully set."
        }

    def verify_pin(self, user_id: str, pin: str) -> Dict[str, Any]:
        """
        Verifies the user's PIN with anti-brute-force protection.
        Locks account for 15 minutes after 3 consecutive wrong attempts.
        """
        lock_status = self.is_locked(user_id)
        if lock_status["is_locked"]:
            return {
                "valid": False,
                "is_locked": True,
                "status": "account_locked",
                "message": f"Account locked due to 3 failed PIN attempts. Please wait {lock_status['remaining_minutes']} minutes."
            }

        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT salt, pin_hash, failed_attempts FROM user_security WHERE user_id = ?", (str(user_id),))
            row = cur.fetchone()
            if not row:
                return {
                    "valid": False,
                    "has_pin": False,
                    "status": "pin_setup_required",
                    "message": "No security PIN has been set for this account yet."
                }

            stored_salt = row["salt"]
            stored_hash = row["pin_hash"]
            failed_attempts = row["failed_attempts"] or 0

            # Derive hash and compare securely against timing attacks
            computed_hash = self._hash_pin(str(pin).strip(), stored_salt)
            if hmac.compare_digest(stored_hash, computed_hash):
                # Valid PIN -> reset failed attempts
                conn.execute("UPDATE user_security SET failed_attempts = 0, locked_until = NULL WHERE user_id = ?", (str(user_id),))
                conn.commit()
                return {
                    "valid": True,
                    "status": "success",
                    "message": "PIN verified successfully."
                }
            else:
                # Wrong PIN -> increment failed attempts
                failed_attempts += 1
                if failed_attempts >= 3:
                    lock_until = (datetime.utcnow() + timedelta(minutes=15)).isoformat()
                    conn.execute("UPDATE user_security SET failed_attempts = ?, locked_until = ? WHERE user_id = ?", (failed_attempts, lock_until, str(user_id)))
                    conn.commit()
                    return {
                        "valid": False,
                        "is_locked": True,
                        "status": "account_locked",
                        "message": "Incorrect PIN. Account is now locked for 15 minutes due to 3 failed attempts."
                    }
                else:
                    conn.execute("UPDATE user_security SET failed_attempts = ? WHERE user_id = ?", (failed_attempts, str(user_id)))
                    conn.commit()
                    remaining = 3 - failed_attempts
                    return {
                        "valid": False,
                        "is_locked": False,
                        "status": "invalid_pin",
                        "remaining_attempts": remaining,
                        "message": f"Incorrect PIN. You have {remaining} attempt(s) remaining."
                    }

security_vault = SecurityVault()
