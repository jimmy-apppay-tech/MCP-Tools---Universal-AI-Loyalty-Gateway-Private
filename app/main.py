from dotenv import load_dotenv
load_dotenv()

from contextlib import asynccontextmanager
import urllib.parse
import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as mcp_router, admin_router
from app.core.admin_security import build_admin_auth_router
from app.core.config import settings
from app.services.tenant_manager import (
    InvalidTenantError,
    TenantAccessError,
    TenantNotFoundError,
    tenant_manager,
)


class TenantContextMiddleware:
    """Pure ASGI middleware that binds validated request tenant to ContextVar without buffering SSE."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        raw_headers = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        query_dict = urllib.parse.parse_qs(
            scope.get("query_string", b"").decode("latin-1"),
            keep_blank_values=False,
        )

        header_tenant = raw_headers.get("x-tenant-id")
        query_tenant = (query_dict.get("tenant_id") or [None])[0]
        host = raw_headers.get("host")

        auth_header = raw_headers.get("authorization", "")
        api_key = raw_headers.get("x-api-key", "").strip()
        if auth_header.startswith("Bearer "):
            api_key = auth_header.split("Bearer ", 1)[1].strip()

        path = scope.get("path", "")
        try:
            tid = tenant_manager.resolve_request_tenant(
                header_tenant=header_tenant,
                query_tenant=query_tenant,
                host=host,
                api_key=api_key or None,
            )
        except TenantAccessError as exc:
            resp = JSONResponse(
                {"status": "error", "error": {"code": "TENANT_FORBIDDEN", "message": str(exc)}},
                status_code=403,
            )
            await resp(scope, receive, send)
            return
        except (InvalidTenantError, TenantNotFoundError) as exc:
            if (path in ("/health", "/", "/setup", "/dashboard", "/debug") or path.startswith("/api/v2/setup") or path.startswith("/api/v2/dashboard")) and not header_tenant and not query_tenant:
                tid = tenant_manager.default_tenant
            else:
                resp = JSONResponse(
                    {"status": "error", "error": {"code": "INVALID_OR_UNKNOWN_TENANT", "message": str(exc)}},
                    status_code=404,
                )
                await resp(scope, receive, send)
                return

        token = tenant_manager.set_current_tenant(tid)
        try:
            await self.app(scope, receive, send)
        finally:
            tenant_manager.reset_current_tenant(token)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        yield
    finally:
        await tenant_manager.aclose_all()


app = FastAPI(
    title="Universal AI Loyalty Gateway (MCP)",
    description="Model Context Protocol Gateway connecting AI agents to any Loyalty & Member CRM",
    version="2.0.0",
    lifespan=lifespan,
)

allowed_origins = settings.get_allowed_origins_list() or ["https://n8n.app360.my"]

# Inner middleware: bind request-scoped tenant before route handlers execute
app.add_middleware(TenantContextMiddleware)

# Outer middleware: CORS for Webviews, n8n, and approved Gateway origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=("*" not in allowed_origins),
    allow_methods=["GET", "POST", "HEAD", "OPTIONS"],
    allow_headers=["*"],
)

# Include MCP & API Routes
app.include_router(build_admin_auth_router())
app.include_router(mcp_router)
app.include_router(admin_router)

@app.get("/")
async def root():
    return JSONResponse(content={
        "service": "Universal AI Loyalty Gateway (MCP)",
        "version": "2.0.0",
        "status": "online",
        "endpoints": {
            "health": "/health",
            "mcp_json_rpc": "/mcp",
            "mcp_sse": "/sse",
            "mcp_runner": "/api/mcp_runner"
        }
    })

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=(settings.ENVIRONMENT == "development")
    )
