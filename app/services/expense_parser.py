import re
from dataclasses import dataclass
from app.services.gemini_client import gemini_client
import logging

logger = logging.getLogger(__name__)


@dataclass
class ParsedExpense:
    is_expense: bool
    amount: float | None = None
    currency: str = "ILS"
    category: str | None = None
    description: str | None = None


CATEGORY_KEYWORDS = {
    "food": ["פיצה", "pizza", "מסעדה", "restaurant", "אוכל", "food", "קפה", "coffee", "burger", "המבורגר", "פלאפל", "שווארמה"],
    "transport": ["דלק", "fuel", "gas", "בנזין", "מונית", "taxi", "אוטובוס", "bus", "רכבת", "train", "חניה", "parking"],
    "groceries": ["סופר", "super", "מכולת", "grocery", "שוק", "market", "ירקות", "vegetables"],
    "entertainment": ["סרט", "movie", "קולנוע", "cinema", "הופעה", "show", "משחק", "game"],
    "utilities": ["חשמל", "electricity", "מים", "water", "גז", "gas", "אינטרנט", "internet"],
    "health": ["רופא", "doctor", "תרופות", "medicine", "pharmacy", "בית מרקחת", "קופת חולים"],
    "shopping": ["בגדים", "clothes", "נעליים", "shoes", "קניות", "shopping"]
}


def detect_category(text: str) -> str:
    text_lower = text.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                return category
    return "other"


SIMPLE_PATTERNS = [
    re.compile(r"^(\d+(?:\.\d+)?)\s+(.+)$"),
    re.compile(r"^(.+?)\s+(\d+(?:\.\d+)?)$"),
    re.compile(r"^(\d+(?:\.\d+)?)\s*(?:שקל|ש\"ח|₪|שקלים)\s+(.+)$"),
    re.compile(r"^(.+?)\s+(\d+(?:\.\d+)?)\s*(?:שקל|ש\"ח|₪|שקלים)?$"),
]


class ExpenseParserService:
    async def parse(self, message: str) -> ParsedExpense:
        message = message.strip()

        if not message:
            return ParsedExpense(is_expense=False)

        result = self._try_regex_parse(message)
        if result and result.is_expense:
            logger.info(f"Regex parsed: {message} -> {result}")
            return result

        logger.info(f"Regex failed, trying Gemini for: {message}")
        return await self._try_gemini_parse(message)

    def _try_regex_parse(self, message: str) -> ParsedExpense | None:
        for pattern in SIMPLE_PATTERNS:
            match = pattern.match(message)
            if match:
                groups = match.groups()
                try:
                    if groups[0].replace(".", "").isdigit():
                        amount = float(groups[0])
                        description = groups[1].strip()
                    else:
                        amount = float(groups[1])
                        description = groups[0].strip()

                    if amount <= 0 or amount > 100000:
                        continue

                    category = detect_category(description)
                    return ParsedExpense(
                        is_expense=True,
                        amount=amount,
                        currency="ILS",
                        category=category,
                        description=description
                    )
                except (ValueError, IndexError):
                    continue
        return None

    async def _try_gemini_parse(self, message: str) -> ParsedExpense:
        result = await gemini_client.extract_expense(message)

        if not result:
            return ParsedExpense(is_expense=False)

        if not result.get("is_expense", False):
            return ParsedExpense(is_expense=False)

        return ParsedExpense(
            is_expense=True,
            amount=result.get("amount"),
            currency=result.get("currency", "ILS"),
            category=result.get("category", "other"),
            description=result.get("description")
        )


expense_parser = ExpenseParserService()
