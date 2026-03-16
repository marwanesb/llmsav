import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.router import api_router

logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    settings = get_settings()
    logging.info(f"Starting Agent 5 Oussama API in {settings.app_env} mode")
    yield
    # Shutdown
    logging.info("Shutting down API")

def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="LLM Agent - SAV", 
        version="1.0.0", 
        description="An AI-powered autonomous system that reads customer support emails, understands them, validates data, automates actions, and generates intelligent replies.",
        lifespan=lifespan
    )
    
    app.add_middleware(
        CORSMiddleware, 
        allow_origins=["*"], 
        allow_credentials=True, 
        allow_methods=["*"], 
        allow_headers=["*"]
    )
    
    app.include_router(api_router, prefix=settings.api_prefix)
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)