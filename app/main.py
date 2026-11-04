import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as mcp_router
from app.core.config import settings

app = FastAPI(
    title="Universal AI Loyalty Gateway (MCP)",
    description="Model Context Protocol Gateway connecting AI agents to any Loyalty & Member CRM",
    version="2.0.0"
)

# CORS middleware for Webviews, Claude, n8n, and external clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include MCP & API Routes
app.include_router(mcp_router)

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
