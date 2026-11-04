"""
Multi-Tenant Universal Driver Manager.
Dynamically resolves and caches CRM drivers per tenant (e.g. 'oasis', 'shopify_store', 'salesforce_brand').
Reads configurations from config/crm/{tenant_id}.yaml.
"""

import os
import logging
from typing import Dict, Optional
from app.services.universal_crm_driver import UniversalCRMDriver

logger = logging.getLogger("tenant_manager")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_CONFIG_DIR = os.path.join(PROJECT_ROOT, "config", "crm")

class TenantCRMManager:
    def __init__(self, config_dir: Optional[str] = None):
        self.config_dir = config_dir or DEFAULT_CONFIG_DIR
        self._drivers: Dict[str, UniversalCRMDriver] = {}
        self.default_tenant = os.getenv("DEFAULT_TENANT_ID", "oasis")

    def get_driver(self, tenant_id: Optional[str] = None) -> UniversalCRMDriver:
        """Retrieve or instantiate a CRM driver for the requested tenant."""
        tid = (tenant_id or self.default_tenant).strip().lower()

        if tid in self._drivers:
            return self._drivers[tid]

        # Look for config/crm/{tid}.yaml or config/crm/app360.yaml
        config_path = os.path.join(self.config_dir, f"{tid}.yaml")
        if not os.path.exists(config_path):
            # Check for legacy alias 'oasis' -> 'app360.yaml'
            if tid == "oasis" and os.path.exists(os.path.join(self.config_dir, "app360.yaml")):
                config_path = os.path.join(self.config_dir, "app360.yaml")
            elif os.path.exists(os.path.join(self.config_dir, "app360.yaml")):
                config_path = os.path.join(self.config_dir, "app360.yaml")
            else:
                logger.warning(f"Tenant config '{config_path}' not found, falling back to app360.yaml")

        driver = UniversalCRMDriver(config_path=config_path)
        self._drivers[tid] = driver
        return driver

# Global multi-tenant manager
tenant_manager = TenantCRMManager()
