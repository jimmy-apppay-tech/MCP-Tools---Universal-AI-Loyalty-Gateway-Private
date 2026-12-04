import os
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    CRM_BASE_URL: str = "https://oasis.api.app360.my/client"
    CRM_API_KEY: str = ""
    CRM_MOBILE_API_KEY: str = ""
    API_EXT_KEY: str = ""
    API_INT_KEY: str = ""
    
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    
    GATEWAY_SECRET_KEY: str = "oasis-mcp-secret-key-change-in-production"
    ALLOWED_CLIENT_API_KEYS: str = "client-key-enterprise-demo,client-key-whatsapp-bot,client-key-telegram-bot"
    CRM_API_KEY: str = ""
    CRM_MOBILE_API_KEY: str = ""
    API_EXT_KEY: str = ""
    API_INT_KEY: str = ""
    
    MAX_PIN_ATTEMPTS: int = 3
    EPHEMERAL_BARCODE_TTL_SECONDS: int = 900  # 15 minutes
    RATE_LIMIT_PER_MINUTE: int = 60
    
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""

    # Redis & Multi-Tenant Configuration
    REDIS_URL: str = ""
    DEFAULT_TENANT_ID: str = "oasis"
    TENANT_API_KEYS_JSON: str = ""
    ALLOWED_ORIGINS: str = "https://n8n.app360.my,https://mcp-tools-universal-ai-loyalty-gateway.onrender.com"
    IMAGE_BASE_URL: str = "https://mcp-tools-universal-ai-loyalty-gateway.onrender.com"

    # Google Wallet Configuration
    GOOGLE_WALLET_ISSUER_ID: str = ""
    GOOGLE_WALLET_SERVICE_ACCOUNT_FILE: str = "google_wallet_service_account.json"
    GOOGLE_WALLET_SERVICE_ACCOUNT_JSON: str = ""

    def get_allowed_keys_list(self) -> List[str]:
        keys = [k.strip() for k in self.ALLOWED_CLIENT_API_KEYS.split(",") if k.strip()]
        for extra in (self.API_EXT_KEY, self.CRM_API_KEY):
            if extra and extra.strip() not in keys:
                keys.append(extra.strip())
        return keys

    def get_allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
