"""Family Finance Agent - Main FastAPI application."""
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import init_db
from app.api.webhook import router as webhook_router
from app.services.vector_db import vector_db
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    logger.info("Starting FamilyFinanceAgent...")
    await init_db()
    vector_db.initialize_collection()
    logger.info("Ready")
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="FamilyFinanceAgent",
    description="Autonomous agent for family finance tracking via WhatsApp",
    version="3.1.0",
    lifespan=lifespan
)

app.include_router(webhook_router)


@app.get("/")
async def root():
    return {
        "name": "FamilyFinanceAgent",
        "version": "3.1.0",
        "endpoints": {
            "webhook": "/webhook/whatsapp",
            "health": "/health"
        }
    }
