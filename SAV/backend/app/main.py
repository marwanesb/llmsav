import logging
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.database import init_db
from app.api.router import api_router
from app.services.email_listener import start_imap_listener_loop

logging.basicConfig(level=logging.INFO)

_poller_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _poller_task
    settings = get_settings()
    logging.info(f"Starting Agents API in {settings.app_env} mode")
    
    # Initialize the database
    init_db()
    
    # Start the IMAP listener background task
    _poller_task = asyncio.create_task(start_imap_listener_loop())
    logging.info("📧 IMAP Poller started successfully")
    
    yield
    
    if _poller_task:
        _poller_task.cancel()
        logging.info("IMAP Poller cancelled on shutdown")
    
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