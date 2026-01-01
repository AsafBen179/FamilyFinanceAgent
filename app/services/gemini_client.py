import google.generativeai as genai
from app.config import get_settings
import logging
import json

logger = logging.getLogger(__name__)
settings = get_settings()

EXPENSE_EXTRACTION_PROMPT = """You are an expense extraction assistant. Analyze the following message and extract expense information.

Message: "{message}"

Return a JSON object with the following fields:
- is_expense: boolean - true if this message describes an expense/purchase
- amount: number - the amount spent (if multiple items, sum them up)
- currency: string - currency code (ILS for shekels, USD for dollars, EUR for euros). Default: ILS
- category: string - one of: food, transport, groceries, entertainment, utilities, health, shopping, other
- description: string - brief description of what was purchased

If not an expense message, return: {{"is_expense": false}}

Respond ONLY with the JSON object, no additional text."""


class GeminiClient:
    def __init__(self):
        if settings.gemini_api_key:
            genai.configure(api_key=settings.gemini_api_key)
            self.model = genai.GenerativeModel("gemini-1.5-flash")
        else:
            self.model = None
            logger.warning("Gemini API key not configured")

    async def extract_expense(self, message: str) -> dict | None:
        if not self.model:
            logger.error("Gemini model not initialized")
            return None

        try:
            prompt = EXPENSE_EXTRACTION_PROMPT.format(message=message)
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
                text = text.strip()

            result = json.loads(text)
            logger.info(f"Gemini extraction result: {result}")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            return None
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return None


gemini_client = GeminiClient()
