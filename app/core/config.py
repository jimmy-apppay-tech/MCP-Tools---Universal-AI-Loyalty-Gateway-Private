import os
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    OASIS_BASE_URL: str = "https://oasis.api.app360.my/client"
    OASIS_API_KEY: str = "5012c3d895e6d7d9a9d4bdd387322c7ff2c24274"
    
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    
    GATEWAY_SECRET_KEY: str = "oasis-mcp-secret-key-change-in-production"
    ALLOWED_CLIENT_API_KEYS: str = "client-key-enterprise-demo,client-key-whatsapp-bot,client-key-telegram-bot"
    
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

    # Google Wallet Configuration
    GOOGLE_WALLET_ISSUER_ID: str = ""
    GOOGLE_WALLET_SERVICE_ACCOUNT_FILE: str = "google_wallet_service_account.json"
    GOOGLE_WALLET_SERVICE_ACCOUNT_JSON: str = ""

    def get_allowed_keys_list(self) -> List[str]:
        return [k.strip() for k in self.ALLOWED_CLIENT_API_KEYS.split(",") if k.strip()]

    def get_allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
