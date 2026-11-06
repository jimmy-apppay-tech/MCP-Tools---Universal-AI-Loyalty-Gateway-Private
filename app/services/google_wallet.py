"""
Google Wallet Loyalty Pass Generator Service
Generates signed Save to Google Wallet JWT tokens and links.
"""

import json
import logging
import os
import time
from typing import Dict, Any, Optional
import jwt
from app.core.config import settings

logger = logging.getLogger("google_wallet")

class GoogleWalletService:
    def __init__(self):
        self.issuer_id = getattr(settings, "GOOGLE_WALLET_ISSUER_ID", "")
        self.service_account_file = getattr(settings, "GOOGLE_WALLET_SERVICE_ACCOUNT_FILE", "google_wallet_service_account.json")
        self.service_account_json_str = getattr(settings, "GOOGLE_WALLET_SERVICE_ACCOUNT_JSON", "")
        self._cached_service_account: Optional[Dict[str, Any]] = None

    def get_service_account(self) -> Optional[Dict[str, Any]]:
        if self._cached_service_account:
            return self._cached_service_account

        # Try inline json string first
        if self.service_account_json_str:
            try:
                self._cached_service_account = json.loads(self.service_account_json_str)
                return self._cached_service_account
            except Exception as e:
                logger.error(f"Failed to parse GOOGLE_WALLET_SERVICE_ACCOUNT_JSON: {e}")

        # Try file path
        if os.path.exists(self.service_account_file):
            try:
                with open(self.service_account_file, "r", encoding="utf-8") as f:
                    self._cached_service_account = json.load(f)
                    return self._cached_service_account
            except Exception as e:
                logger.error(f"Failed to read {self.service_account_file}: {e}")

        return None

    def is_configured(self) -> bool:
        sa = self.get_service_account()
        return bool(self.issuer_id and sa and sa.get("client_email") and sa.get("private_key"))

    def build_loyalty_class(self, brand_name: str = "Oasis Loyalty", logo_url: Optional[str] = None) -> Dict[str, Any]:
        """Builds standard Google Wallet Loyalty Class definition."""
        class_id = f"{self.issuer_id or 'DEMO_ISSUER'}.oasis_loyalty_program"
        logo = logo_url or "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/merchant/fb6fdd6925d98eb26fbe01a0a7957f70aab8c1a6.png"

        return {
            "id": class_id,
            "issuerName": brand_name,
            "programName": f"{brand_name} Club",
            "programLogo": {
                "sourceUri": {
                    "uri": logo
                },
                "contentDescription": {
                    "defaultValue": {
                        "language": "en-US",
                        "value": f"{brand_name} Logo"
                    }
                }
            },
            "hexBackgroundColor": "#0f172a",
            "reviewStatus": "UNDER_REVIEW"
        }

    def build_loyalty_object(
        self,
        user_id: str,
        fullname: str,
        crm_qr_token: str,
        points: int,
        wallet_balance: float,
        tier_name: str = "VIP Member",
        vouchers_count: int = 0
    ) -> Dict[str, Any]:
        """Builds Google Wallet Loyalty Object for specific customer."""
        issuer = self.issuer_id or "DEMO_ISSUER"
        class_id = f"{issuer}.oasis_loyalty_program"
        object_id = f"{issuer}.oasis_user_{user_id}"

        return {
            "id": object_id,
            "classId": class_id,
            "state": "ACTIVE",
            "accountId": str(user_id),
            "accountName": fullname,
            "barcode": {
                "type": "QR_CODE",
                "value": crm_qr_token,
                "alternateText": f"ID: #{user_id}"
            },
            "loyaltyPoints": {
                "label": "Points",
                "balance": {
                    "int": points
                }
            },
            "secondaryLoyaltyPoints": {
                "label": "Wallet Balance",
                "balance": {
                    "string": f"RM {wallet_balance:.2f}"
                }
            },
            "textModulesData": [
                {
                    "id": "tier",
                    "header": "Membership Tier",
                    "body": tier_name
                },
                {
                    "id": "vouchers",
                    "header": "Active Vouchers",
                    "body": f"{vouchers_count} Ready to Redeem"
                }
            ]
        }

    def create_save_url(
        self,
        user_id: str,
        fullname: str,
        crm_qr_token: str,
        points: int,
        wallet_balance: float,
        tier_name: str = "VIP Member",
        vouchers_count: int = 0,
        brand_name: str = "Oasis Loyalty"
    ) -> Dict[str, Any]:
        """Creates cryptographically signed Save to Google Wallet URL."""
        loyalty_class = self.build_loyalty_class(brand_name=brand_name)
        loyalty_object = self.build_loyalty_object(
            user_id=user_id,
            fullname=fullname,
            crm_qr_token=crm_qr_token,
            points=points,
            wallet_balance=wallet_balance,
            tier_name=tier_name,
            vouchers_count=vouchers_count
        )

        sa = self.get_service_account()
        if not self.is_configured() or not sa:
            # Demo / Setup Mode
            return {
                "status": "setup_required",
                "configured": False,
                "message": "Google Wallet Service Account or Issuer ID is not configured yet.",
                "preview_payload": {
                    "loyalty_class": loyalty_class,
                    "loyalty_object": loyalty_object
                },
                "instructions": "Place your Google Cloud Service Account JSON file at google_wallet_service_account.json and set GOOGLE_WALLET_ISSUER_ID in .env."
            }

        claims = {
            "iss": sa["client_email"],
            "aud": "google",
            "typ": "savetowallet",
            "iat": int(time.time()),
            "origins": [],
            "payload": {
                "loyaltyClasses": [loyalty_class],
                "loyaltyObjects": [loyalty_object]
            }
        }

        headers = {}
        if "private_key_id" in sa:
            headers["kid"] = sa["private_key_id"]

        token = jwt.encode(
            claims,
            sa["private_key"],
            algorithm="RS256",
            headers=headers
        )

        save_url = f"https://pay.google.com/gp/v/save/{token}"
        return {
            "status": "success",
            "configured": True,
            "save_url": save_url,
            "token": token
        }

google_wallet_service = GoogleWalletService()
