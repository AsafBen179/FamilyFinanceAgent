"""Financial Engine - core financial calculations and analysis."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract
from datetime import datetime
from dateutil.relativedelta import relativedelta
from app.models import Expense, Income, Budget
import logging

logger = logging.getLogger(__name__)


class FinancialEngine:
    """Handles financial calculations: disposable income, budgets, burn rate."""

    async def get_monthly_income(
        self,
        session: AsyncSession,
        family_id: str,
        month: int | None = None,
        year: int | None = None
    ) -> float:
        """Get total income for a month."""
        now = datetime.utcnow()
        month = month or now.month
        year = year or now.year

        query = (
            select(func.sum(Income.amount))
            .where(Income.family_id == family_id)
            .where(extract("month", Income.timestamp) == month)
            .where(extract("year", Income.timestamp) == year)
        )
        result = await session.execute(query)
        return result.scalar() or 0.0

    async def get_fixed_expenses(
        self,
        session: AsyncSession,
        family_id: str,
        month: int | None = None,
        year: int | None = None
    ) -> float:
        """Get total fixed expenses (rent, subscriptions) for a month."""
        now = datetime.utcnow()
        month = month or now.month
        year = year or now.year

        query = (
            select(func.sum(Expense.amount))
            .where(Expense.family_id == family_id)
            .where(Expense.is_fixed == True)
            .where(extract("month", Expense.timestamp) == month)
            .where(extract("year", Expense.timestamp) == year)
        )
        result = await session.execute(query)
        return result.scalar() or 0.0

    async def get_variable_expenses(
        self,
        session: AsyncSession,
        family_id: str,
        month: int | None = None,
        year: int | None = None
    ) -> float:
        """Get total variable expenses for a month."""
        now = datetime.utcnow()
        month = month or now.month
        year = year or now.year

        query = (
            select(func.sum(Expense.amount))
            .where(Expense.family_id == family_id)
            .where(Expense.is_fixed == False)
            .where(extract("month", Expense.timestamp) == month)
            .where(extract("year", Expense.timestamp) == year)
        )
        result = await session.execute(query)
        return result.scalar() or 0.0

    async def calculate_disposable_income(
        self,
        session: AsyncSession,
        family_id: str,
        month: int | None = None,
        year: int | None = None
    ) -> dict:
        """
        Calculate disposable income: Income - Fixed Expenses.
        This is the real budget for variable spending.
        """
        income = await self.get_monthly_income(session, family_id, month, year)
        fixed = await self.get_fixed_expenses(session, family_id, month, year)
        variable = await self.get_variable_expenses(session, family_id, month, year)
        disposable = income - fixed

        return {
            "income": income,
            "fixed_expenses": fixed,
            "disposable_income": disposable,
            "variable_spent": variable,
            "remaining": disposable - variable
        }

    async def suggest_budget_limit(
        self,
        session: AsyncSession,
        family_id: str,
        category: str,
        months_back: int = 3
    ) -> dict:
        """Suggest a budget limit based on historical spending."""
        now = datetime.utcnow()
        totals = []

        for i in range(months_back):
            date = now - relativedelta(months=i)
            query = (
                select(func.sum(Expense.amount))
                .where(Expense.family_id == family_id)
                .where(Expense.category == category)
                .where(Expense.is_fixed == False)
                .where(extract("month", Expense.timestamp) == date.month)
                .where(extract("year", Expense.timestamp) == date.year)
            )
            result = await session.execute(query)
            total = result.scalar() or 0.0
            totals.append(total)

        avg = sum(totals) / len(totals) if totals else 0
        max_val = max(totals) if totals else 0

        return {
            "category": category,
            "average": round(avg, 2),
            "max": round(max_val, 2),
            "suggested_limit": round(avg * 1.1, 2),  # 10% buffer
            "months_analyzed": months_back
        }

    async def calculate_burn_rate(
        self,
        session: AsyncSession,
        family_id: str
    ) -> dict:
        """
        Calculate daily burn rate and project when money runs out.
        Returns warning info if on track to overspend.
        """
        now = datetime.utcnow()
        day_of_month = now.day
        days_in_month = (now.replace(month=now.month % 12 + 1, day=1) - relativedelta(days=1)).day

        finances = await self.calculate_disposable_income(session, family_id)
        variable_spent = finances["variable_spent"]
        remaining = finances["remaining"]
        disposable = finances["disposable_income"]

        if day_of_month == 0 or variable_spent == 0:
            return {"status": "ok", "message": "Not enough data"}

        daily_rate = variable_spent / day_of_month
        days_left = days_in_month - day_of_month
        projected_total = variable_spent + (daily_rate * days_left)

        if projected_total > disposable and disposable > 0:
            # Calculate when money runs out
            days_until_zero = remaining / daily_rate if daily_rate > 0 else days_left
            runout_day = min(day_of_month + int(days_until_zero), days_in_month)

            return {
                "status": "warning",
                "daily_rate": round(daily_rate, 2),
                "projected_total": round(projected_total, 2),
                "disposable_income": round(disposable, 2),
                "overspend_amount": round(projected_total - disposable, 2),
                "runout_day": runout_day,
                "message": f"At this rate, you'll exceed your budget by {round(projected_total - disposable)} ILS. Money runs out around day {runout_day}."
            }

        return {
            "status": "ok",
            "daily_rate": round(daily_rate, 2),
            "projected_total": round(projected_total, 2),
            "remaining": round(remaining, 2),
            "message": "On track"
        }

    async def get_category_budget(
        self,
        session: AsyncSession,
        family_id: str,
        category: str
    ) -> Budget | None:
        """Get the budget limit for a category."""
        query = (
            select(Budget)
            .where(Budget.family_id == family_id)
            .where(Budget.category == category)
        )
        result = await session.execute(query)
        return result.scalar_one_or_none()

    async def set_category_budget(
        self,
        session: AsyncSession,
        family_id: str,
        category: str,
        limit_amount: float
    ) -> Budget:
        """Set or update a budget limit for a category."""
        existing = await self.get_category_budget(session, family_id, category)

        if existing:
            existing.limit_amount = limit_amount
            return existing

        budget = Budget(
            family_id=family_id,
            category=category,
            limit_amount=limit_amount
        )
        session.add(budget)
        await session.flush()
        return budget

    async def check_budget_status(
        self,
        session: AsyncSession,
        family_id: str,
        category: str
    ) -> dict | None:
        """Check spending vs budget for a category."""
        budget = await self.get_category_budget(session, family_id, category)
        if not budget:
            return None

        now = datetime.utcnow()
        query = (
            select(func.sum(Expense.amount))
            .where(Expense.family_id == family_id)
            .where(Expense.category == category)
            .where(Expense.is_fixed == False)
            .where(extract("month", Expense.timestamp) == now.month)
            .where(extract("year", Expense.timestamp) == now.year)
        )
        result = await session.execute(query)
        spent = result.scalar() or 0.0

        remaining = budget.limit_amount - spent
        percent_used = (spent / budget.limit_amount * 100) if budget.limit_amount > 0 else 0

        return {
            "category": category,
            "limit": budget.limit_amount,
            "spent": round(spent, 2),
            "remaining": round(remaining, 2),
            "percent_used": round(percent_used, 1),
            "over_budget": remaining < 0
        }


financial_engine = FinancialEngine()
