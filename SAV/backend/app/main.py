import logging
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.router import api_router
from app.core.database import init_db

import sys
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app_errors.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
_poller_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.info(f"Starting Agents API in {settings.app_env} mode")
    # init_db()  # Commented out to prevent hanging on Postgres schema locks
    yield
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
        allow_credentials=False, 
        allow_methods=["*"], 
        allow_headers=["*"],
        max_age=0
    )
    
    app.include_router(api_router, prefix=settings.api_prefix)
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)