
from fastapi import FastAPI

from app.api.v1.agents import router as agents_router
from app.api.v1.auth import router as auth_router
from app.api.v1.approvals import router as approvals_router
from app.api.v1.runtime import router as runtime_router

app = FastAPI(
    title="AI Marketing OS API",
    description="Backend API for the multi-tenant AI Marketing OS platform.",
    version="0.1.0",
)

app.include_router(agents_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(approvals_router, prefix="/api/v1")
app.include_router(runtime_router, prefix="/api/v1")


@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "service": "ai-marketing-os-backend",
        "version": "0.1.0",
    }
