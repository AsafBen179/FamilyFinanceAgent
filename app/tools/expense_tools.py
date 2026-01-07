"""Tool for recording new expenses with proactive alerts."""
import json
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Expense
from app.services.vector_db import vector_db
from app.services.financial_engine import financial_engine
import logging

logger = logging.getLogger(__name__)


async def add_expense(
    session: AsyncSession,
    family_id: str,
    user_id: str,
    amount: float,
    description: str,
    category: str,
    currency: str = "ILS",
    is_fixed: bool = False
) -> str:
    """Record a new expense to database and vector memory. Checks burn rate after adding."""
    expense = Expense(
        family_id=family_id,
        user_id=user_id,
        amount=amount,
        currency=currency,
        description=description,
        category=category,
        raw_text=f"{amount} {description}",
        is_fixed=is_fixed
    )
    session.add(expense)
    await session.flush()

    # Store in vector DB for semantic search
    try:
        vector_db.add_expense(
            expense_id=str(expense.id),
            expense_text=description,
            metadata={"category": category, "amount": amount, "family_id": family_id}
        )
    except Exception as e:
        logger.warning(f"Vector DB error: {e}")

    logger.info(f"Added expense: {amount} {currency} - {description} [{category}]")

    result = {
        "status": "success",
        "type": "expense_added",
        "amount": amount,
        "currency": currency,
        "description": description,
        "category": category,
        "is_fixed": is_fixed
    }

    # Proactive alert: check burn rate for variable expenses
    if not is_fixed:
        try:
            burn_data = await financial_engine.calculate_burn_rate(session, family_id)
            if burn_data.get("status") == "warning":
                result["warning"] = {
                    "type": "overspending",
                    "daily_rate": burn_data["daily_rate"],
                    "projected_total": burn_data["projected_total"],
                    "budget": burn_data["disposable_income"],
                    "overspend_amount": burn_data["overspend_amount"]
                }
        except Exception as e:
            logger.warning(f"Burn rate check failed: {e}")

    return json.dumps(result, ensure_ascii=False)
