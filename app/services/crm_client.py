import httpx
import logging
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger("oasis_crm")

class OasisCRMClient:
    def __init__(self):
        self.base_url = settings.CRM_BASE_URL.rstrip("/")
        self.api_key = settings.API_EXT_KEY or settings.CRM_API_KEY
        self.headers = {
            "apikey": self.api_key,
            "User-Agent": "Universal-Loyalty-MCP-Gateway/1.0.0 (FastAPI; Enterprise Client)"
        }

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url, headers=self.headers, params=params)
                if response.status_code == 200:
                    try:
                        return response.json()
                    except Exception:
                        return {"status": "error", "message": "Non-JSON response from CRM", "raw": response.text[:200]}
                elif response.status_code == 404:
                    return {"status": "not_found", "message": f"Resource not found: {endpoint}"}
                elif response.status_code == 403:
                    return {"status": "forbidden", "message": "CRM API key forbidden or endpoint unauthorized"}
                else:
                    return {"status": "error", "code": response.status_code, "message": response.text}
            except Exception as e:
                logger.error(f"CRM GET {url} failed: {e}")
                return {"status": "error", "message": str(e)}

    async def post(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        async with httpx.AsyncClient(timeout=12.0) as client:
            try:
                response = await client.post(url, headers=self.headers, json=data)
                if response.status_code in (200, 201):
                    try:
                        return response.json()
                    except Exception:
                        return {"status": "success", "raw": response.text[:200]}
                else:
                    return {"status": "error", "code": response.status_code, "message": response.text}
            except Exception as e:
                logger.error(f"CRM POST {url} failed: {e}")
                return {"status": "error", "message": str(e)}

crm_client = OasisCRMClient()
