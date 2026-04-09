from fastapi import APIRouter
from app.api.endpoints import router as core_router
from app.api.analytics_endpoints import router as analytics_router

api_router = APIRouter()
api_router.include_router(core_router, tags=["core"])
api_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
