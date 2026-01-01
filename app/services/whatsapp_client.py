import httpx
from app.config import get_settings
import logging
import base64

logger = logging.getLogger(__name__)
settings = get_settings()


class WhatsAppClient:
    def __init__(self):
        self.base_url = settings.whatsapp_api_url
        self.api_key = settings.whatsapp_api_key
        self.headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key
        }

    async def send_message(self, phone_number: str, text: str) -> dict:
        try:
            number = phone_number.split("@")[0] if "@" in phone_number else phone_number

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/send",
                    headers=self.headers,
                    json={"phoneNumber": number, "message": text}
                )
                response.raise_for_status()
                result = response.json()
                logger.info(f"Message sent to {number}: {result}")
                return result
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return {"success": False, "error": str(e)}

    async def reply_to_message(self, message_id: str, text: str) -> dict:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/messages/reply",
                    headers=self.headers,
                    json={
                        "messageId": message_id,
                        "reply": text
                    }
                )
                response.raise_for_status()
                result = response.json()
                logger.info(f"Reply sent to message {message_id}: {result}")
                return result
        except Exception as e:
            logger.error(f"Failed to reply to message: {e}")
            return {"success": False, "error": str(e)}

    async def send_image(self, phone_number: str, image_path: str, caption: str = "") -> dict:
        try:
            number = phone_number.split("@")[0] if "@" in phone_number else phone_number

            with open(image_path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode()

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/send-media",
                    headers=self.headers,
                    json={"phoneNumber": number, "media": image_data, "caption": caption}
                )
                response.raise_for_status()
                result = response.json()
                logger.info(f"Image sent to {number}: {result}")
                return result
        except Exception as e:
            logger.error(f"Failed to send image: {e}")
            return {"success": False, "error": str(e)}

    async def get_status(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/api/status",
                    headers=self.headers
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to get WhatsApp status: {e}")
            return {"success": False, "error": str(e)}


whatsapp_client = WhatsAppClient()
