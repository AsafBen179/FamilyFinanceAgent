"""Financial tools for the agent - budgets, income, analysis."""
import json
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.financial_engine import financial_engine
from app.models import Income
import logging

logger = logging.getLogger(__name__)


async def add_income(
    session: AsyncSession,
    family_id: str,
    user_id: str,
    amount: float,
    source: str,
    is_fixed: bool = True,
    description: str | None = None
) -> str:
    """Record income (salary, freelance, etc.)."""
    income = Income(
        family_id=family_id,
        user_id=user_id,
        amount=amount,
        source=source,
        description=description or source,
        is_fixed=is_fixed
    )
    session.add(income)
    await session.flush()

    logger.info(f"Added income: {amount} ILS from {source} ({'fixed' if is_fixed else 'one-time'})")

    result = {
        "status": "success",
        "type": "income_added",
        "amount": amount,
        "currency": "ILS",
        "source": source,
        "is_fixed": is_fixed
    }
    return json.dumps(result, ensure_ascii=False)


async def get_financial_summary(
    session: AsyncSession,
    family_id: str
) -> str:
    """Get financial summary: income, fixed expenses, disposable income."""
    data = await financial_engine.calculate_disposable_income(session, family_id)

    result = {
        "type": "financial_summary",
        "currency": "ILS",
        "income": data['income'],
        "fixed_expenses": data['fixed_expenses'],
        "disposable_income": data['disposable_income'],
        "variable_spent": data['variable_spent'],
        "remaining": data['remaining']
    }
    return json.dumps(result, ensure_ascii=False)


async def suggest_budget(
    session: AsyncSession,
    family_id: str,
    category: str
) -> str:
    """Suggest a budget limit for a category based on history."""
    suggestion = await financial_engine.suggest_budget_limit(session, family_id, category)

    result = {
        "type": "budget_suggestion",
        "category": category,
        "currency": "ILS",
        "average_spending": suggestion['average'],
        "peak_spending": suggestion['max'],
        "suggested_limit": suggestion['suggested_limit'],
        "months_analyzed": suggestion['months_analyzed']
    }
    return json.dumps(result, ensure_ascii=False)


async def set_budget(
    session: AsyncSession,
    family_id: str,
    category: str,
    limit_amount: float
) -> str:
    """Set a budget limit for a category."""
    await financial_engine.set_category_budget(session, family_id, category, limit_amount)
    logger.info(f"Set budget for {category}: {limit_amount} ILS")

    result = {
        "status": "success",
        "type": "budget_set",
        "category": category,
        "limit_amount": limit_amount,
        "currency": "ILS"
    }
    return json.dumps(result, ensure_ascii=False)


async def check_budget(
    session: AsyncSession,
    family_id: str,
    category: str
) -> str:
    """Check current spending vs budget for a category."""
    status = await financial_engine.check_budget_status(session, family_id, category)

    if not status:
        result = {
            "type": "budget_status",
            "category": category,
            "has_budget": False
        }
        return json.dumps(result, ensure_ascii=False)

    result = {
        "type": "budget_status",
        "category": category,
        "has_budget": True,
        "currency": "ILS",
        "limit": status['limit'],
        "spent": status['spent'],
        "percent_used": status['percent_used'],
        "remaining": status['remaining'],
        "over_budget": status['over_budget']
    }
    return json.dumps(result, ensure_ascii=False)


async def get_burn_rate(
    session: AsyncSession,
    family_id: str
) -> str:
    """Get spending burn rate and projection."""
    data = await financial_engine.calculate_burn_rate(session, family_id)

    result = {
        "type": "burn_rate",
        "status": data["status"],
        "currency": "ILS",
        "daily_rate": data['daily_rate'],
        "projected_total": data['projected_total'],
        "disposable_income": data.get('disposable_income', 0),
        "remaining": data.get('remaining', 0)
    }

    if data["status"] == "warning":
        result["overspend_amount"] = data['overspend_amount']

    return json.dumps(result, ensure_ascii=False)
