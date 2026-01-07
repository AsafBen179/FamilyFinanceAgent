"""WhatsApp message processor - routes messages to the agent."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import User, WhatsAppGroup
from app.services.agent import agent_service
from app.services.whatsapp_client import whatsapp_client
import logging

logger = logging.getLogger(__name__)


class MessageProcessor:
    """Handles incoming WhatsApp messages and routes them to the agent."""

    async def process(self, session: AsyncSession, payload: dict) -> dict:
        """Process an incoming WhatsApp message."""
        chat_id = payload.get("from", "")
        message = payload.get("body", "").strip()
        sender_id = self._get_sender_id(payload)

        logger.info(f"Message from {sender_id}: {message}")

        if not message:
            return {"status": "ignored", "reason": "empty"}

        # Identify the user and family
        family_id = await self._get_family_id(session, chat_id, sender_id, payload)
        if not family_id:
            return {"status": "ignored", "reason": "unknown user/group"}

        # Process through agent
        response = await agent_service.process_message(
            db_session=session,
            family_id=family_id,
            user_id=sender_id,
            message=message
        )

        # Send response back via WhatsApp
        await self._send_response(chat_id, payload.get("id"), response)

        return {"status": "processed", "response": response}

    async def _get_family_id(
        self,
        session: AsyncSession,
        chat_id: str,
        sender_id: str,
        payload: dict
    ) -> str | None:
        """Determine the family_id from chat context."""
        is_group = "@g.us" in chat_id

        if is_group:
            result = await session.execute(
                select(WhatsAppGroup).where(WhatsAppGroup.group_id == chat_id)
            )
            group = result.scalar_one_or_none()
            return group.family_id if group else None

        result = await session.execute(
            select(User).where(User.whatsapp_id == sender_id)
        )
        user = result.scalar_one_or_none()

        if not user and payload.get("fromMe"):
            return None  # Ignore fromMe from unregistered users

        return user.family_id if user else None

    async def _send_response(self, chat_id: str, message_id: str | None, text: str):
        """Send response back to WhatsApp."""
        is_group = "@g.us" in chat_id

        if is_group and message_id:
            await whatsapp_client.reply_to_message(message_id, text)
        else:
            await whatsapp_client.send_message(chat_id, text)

    def _get_sender_id(self, payload: dict) -> str:
        """Extract sender ID from payload."""
        if payload.get("isGroupMsg") and payload.get("author"):
            return payload["author"]
        return payload.get("from", "")


message_processor = MessageProcessor()
