"""Tools for generating expense reports."""
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract
from datetime import datetime
from dateutil.relativedelta import relativedelta
from app.models import Expense
from app.categories import CATEGORY_KEYS, is_valid_category, CATEGORIES
import logging

logger = logging.getLogger(__name__)


async def get_expenses_report(
    session: AsyncSession,
    family_id: str,
    month: int | None = None,
    year: int | None = None,
    category: str | None = None
) -> str:
    """Get expense breakdown for a specific month."""
    now = datetime.utcnow()
    month = month or now.month
    year = year or now.year

    query = (
        select(
            Expense.category,
            func.sum(Expense.amount).label("total"),
            func.count(Expense.id).label("count")
        )
        .where(Expense.family_id == family_id)
        .where(extract("month", Expense.timestamp) == month)
        .where(extract("year", Expense.timestamp) == year)
    )

    if category and is_valid_category(category):
        query = query.where(Expense.category == category.lower())

    query = query.group_by(Expense.category)
    result = await session.execute(query)
    data = result.all()

    categories_data = []
    total = 0
    for row in data:
        cat = row.category or "other"
        amount = float(row.total)
        total += amount
        categories_data.append({
            "category": cat,
            "amount": amount,
            "count": row.count
        })

    response = {
        "type": "expenses_report",
        "month": month,
        "year": year,
        "currency": "ILS",
        "filter_category": category,
        "categories": categories_data,
        "total": total,
        "has_data": len(categories_data) > 0
    }
    return json.dumps(response, ensure_ascii=False)


async def get_category_summary(
    session: AsyncSession,
    family_id: str,
    category: str,
    months_back: int = 3
) -> str:
    """Get spending trend for a category over recent months."""
    if not is_valid_category(category):
        response = {
            "type": "category_summary",
            "error": "invalid_category",
            "valid_categories": sorted(list(CATEGORY_KEYS))
        }
        return json.dumps(response, ensure_ascii=False)

    now = datetime.utcnow()
    months_data = []
    grand_total = 0

    for i in range(months_back):
        date = now - relativedelta(months=i)

        query = (
            select(func.sum(Expense.amount))
            .where(Expense.family_id == family_id)
            .where(Expense.category == category.lower())
            .where(extract("month", Expense.timestamp) == date.month)
            .where(extract("year", Expense.timestamp) == date.year)
        )

        result = await session.execute(query)
        total = result.scalar() or 0
        grand_total += total
        months_data.append({
            "month": date.month,
            "year": date.year,
            "amount": total
        })

    avg = grand_total / months_back if months_back else 0

    response = {
        "type": "category_summary",
        "category": category,
        "currency": "ILS",
        "months_back": months_back,
        "months": months_data,
        "total": grand_total,
        "average": avg
    }
    return json.dumps(response, ensure_ascii=False)
