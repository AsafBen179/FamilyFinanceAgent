from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import User, WhatsAppGroup, Expense
from app.services.expense_parser import expense_parser
from app.services.whatsapp_client import whatsapp_client
from app.services.report_generator import report_generator
import logging

logger = logging.getLogger(__name__)

REPORT_KEYWORDS = ["דוח", "report", "דו\"ח", "סיכום"]


class MessageProcessor:
    def is_group_message(self, chat_id: str) -> bool:
        return "@g.us" in chat_id

    def is_report_command(self, message: str) -> bool:
        message_lower = message.strip().lower()
        return any(keyword in message_lower for keyword in REPORT_KEYWORDS)

    def extract_sender_id(self, payload: dict) -> str:
        from_me = payload.get("fromMe", False)
        is_group = payload.get("isGroupMsg", False)

        if is_group:
            if payload.get("author"):
                return payload["author"]

        return payload.get("from", "")

    async def get_user_by_whatsapp_id(self, session: AsyncSession, whatsapp_id: str) -> User | None:
        result = await session.execute(select(User).where(User.whatsapp_id == whatsapp_id))
        return result.scalar_one_or_none()

    async def get_group_by_id(self, session: AsyncSession, group_id: str) -> WhatsAppGroup | None:
        result = await session.execute(select(WhatsAppGroup).where(WhatsAppGroup.group_id == group_id))
        return result.scalar_one_or_none()

    async def process(self, session: AsyncSession, payload: dict) -> dict:
        chat_id = payload.get("from", "")
        message_body = payload.get("body", "")
        from_me = payload.get("fromMe", False)
        sender_id = self.extract_sender_id(payload)

        logger.info(f"Processing message - Chat: {chat_id}, Sender: {sender_id}, FromMe: {from_me}")
        logger.info(f"Message content: {message_body}")

        if self.is_group_message(chat_id):
            group = await self.get_group_by_id(session, chat_id)
            if not group:
                logger.warning(f"Unknown group: {chat_id}")
                return {"status": "ignored", "reason": "unknown group"}
            family_id = group.family_id
            user = await self.get_user_by_whatsapp_id(session, sender_id)
        else:
            user = await self.get_user_by_whatsapp_id(session, sender_id)
            if not user:
                if from_me:
                    logger.info(f"fromMe message from unregistered user: {sender_id}")
                    return {"status": "ignored", "reason": "fromMe user not registered"}
                logger.warning(f"Unknown sender: {sender_id}")
                return {"status": "ignored", "reason": "unknown sender"}
            family_id = user.family_id

        logger.info(f"Identified family_id: {family_id}")

        if self.is_report_command(message_body):
            logger.info(f"Report command detected from family: {family_id}")
            image_path, total_spend = await report_generator.generate_monthly_report(session, family_id)
            message_id = payload.get("id")

            if image_path:
                caption = f"Monthly Expense Report\nTotal: {total_spend:.2f} ILS"
                # TODO: send_image needs to support reply - for now just send
                await whatsapp_client.send_image(chat_id, image_path, caption)
                return {"status": "report_sent", "total_spend": total_spend}
            else:
                if message_id and self.is_group_message(chat_id):
                    await whatsapp_client.reply_to_message(message_id, "No expenses recorded this month.")
                return {"status": "report_empty"}

        parsed = await expense_parser.parse(message_body)

        if not parsed.is_expense:
            logger.info(f"Message not recognized as expense: {message_body}")
            return {"status": "ignored", "reason": "not an expense"}

        expense = Expense(
            family_id=family_id,
            user_id=sender_id,
            amount=parsed.amount,
            currency=parsed.currency,
            description=parsed.description,
            category=parsed.category,
            raw_text=message_body
        )
        session.add(expense)
        await session.flush()

        logger.info(f"Expense saved: {expense.id} - {expense.amount} {expense.currency} ({expense.category})")

        if self.is_group_message(chat_id):
            confirmation = f"✓ {parsed.amount} {parsed.currency} - {parsed.description} [{parsed.category}]"
            message_id = payload.get("id")
            if message_id:
                await whatsapp_client.reply_to_message(message_id, confirmation)
            else:
                logger.warning("No message ID for reply, skipping confirmation")

        return {
            "status": "expense_saved",
            "expense_id": expense.id,
            "amount": expense.amount,
            "currency": expense.currency,
            "category": expense.category
        }


message_processor = MessageProcessor()
