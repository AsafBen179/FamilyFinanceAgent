from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import init_db
from app.api.webhook import router as webhook_router
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting FamilyFinanceAgent2...")
    await init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down FamilyFinanceAgent2...")


app = FastAPI(
    title="FamilyFinanceAgent2",
    description="Family expense tracking via WhatsApp with fromMe support",
    version="2.0.0",
    lifespan=lifespan
)

app.include_router(webhook_router)


@app.get("/")
async def root():
    return {
        "name": "FamilyFinanceAgent2",
        "version": "2.0.0",
        "description": "Family expense tracker with WhatsApp integration",
        "endpoints": {
            "webhook": "/webhook/whatsapp",
            "health": "/health"
        }
    }
