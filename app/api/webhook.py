from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.services.message_processor import message_processor
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


class WebhookPayload(BaseModel):
    id: str
    from_: str
    to: str
    body: str
    timestamp: int
    fromMe: bool
    isGroupMsg: bool
    author: Optional[str] = None
    notifyName: Optional[str] = None
    type: Optional[str] = None

    class Config:
        populate_by_name = True
        extra = "allow"


class WebhookEvent(BaseModel):
    event: str
    payload: dict


@router.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    raw_body = await request.json()
    logger.info(f"Webhook received: {raw_body}")

    try:
        event = WebhookEvent(**raw_body)
    except Exception as e:
        logger.error(f"Failed to parse webhook payload: {e}")
        return {"status": "error", "message": "Invalid payload"}

    if event.event != "message":
        logger.info(f"Ignoring non-message event: {event.event}")
        return {"status": "ignored", "reason": "non-message event"}

    payload = event.payload

    payload["from"] = payload.get("from", "")

    result = await message_processor.process(db, payload)

    return result


@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "FamilyFinanceAgent2"}
