import os
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    CRM_BASE_URL: str = "https://oasis.api.app360.my/client"
    API_EXT_KEY: str = ""
    API_INT_KEY: str = ""

    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    ALLOWED_CLIENT_API_KEYS: str = ""

    # Redis & Multi-Tenant Configuration
    REDIS_URL: str = ""
    TENANT_API_KEYS_JSON: str = ""
    ALLOWED_ORIGINS: str = "https://n8n.app360.my"
    IMAGE_BASE_URL: str = "http://app360-mcp:8000"

    def get_allowed_keys_list(self) -> List[str]:
        keys = [k.strip() for k in self.ALLOWED_CLIENT_API_KEYS.split(",") if k.strip()]
        for extra in (self.API_EXT_KEY,):
            if extra and extra.strip() not in keys:
                keys.append(extra.strip())
        return keys

    def get_allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    def validate_production_secrets(self) -> None:
        if os.getenv("ENVIRONMENT", self.ENVIRONMENT).strip().lower() != "production":
            return
        if not (os.getenv("ADMIN_KEY", "").strip() or os.getenv("ADMIN_API_KEY", "").strip()):
            raise RuntimeError("Refusing to start in production without ADMIN_KEY.")
        if not self.get_allowed_keys_list():
            raise RuntimeError("Refusing to start in production without ALLOWED_CLIENT_API_KEYS or API_EXT_KEY.")
        if any("client-key-" in k for k in self.get_allowed_keys_list()):
            raise RuntimeError("Refusing to start in production with placeholder client-key-*.")
        if not (os.getenv("CRM_API_KEY", "").strip() or os.getenv("API_INT_KEY", "").strip()):
            raise RuntimeError("Refusing to start in production without CRM_API_KEY.")

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
