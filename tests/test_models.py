"""Tests for database models."""
import pytest
from datetime import datetime
from app.models import Expense, Income, Budget, RecurringExpense


class TestExpenseModel:
    """Tests for Expense model."""

    async def test_create_variable_expense(self, db_session, family_id, user_id):
        """Test creating a variable expense."""
        expense = Expense(
            family_id=family_id,
            user_id=user_id,
            amount=50.0,
            currency="ILS",
            description="pizza",
            category="dining",
            is_fixed=False
        )
        db_session.add(expense)
        await db_session.flush()

        assert expense.id is not None
        assert expense.amount == 50.0
        assert expense.category == "dining"
        assert expense.is_fixed is False
        assert expense.timestamp is not None

    async def test_create_fixed_expense(self, db_session, family_id, user_id):
        """Test creating a fixed expense."""
        expense = Expense(
            family_id=family_id,
            user_id=user_id,
            amount=3500.0,
            currency="ILS",
            description="rent",
            category="home",
            is_fixed=True
        )
        db_session.add(expense)
        await db_session.flush()

        assert expense.id is not None
        assert expense.is_fixed is True

    async def test_expense_default_currency(self, db_session, family_id, user_id):
        """Test expense defaults to ILS currency."""
        expense = Expense(
            family_id=family_id,
            user_id=user_id,
            amount=100.0,
            description="test",
            category="other"
        )
        db_session.add(expense)
        await db_session.flush()

        assert expense.currency == "ILS"


class TestIncomeModel:
    """Tests for Income model."""

    async def test_create_fixed_income(self, db_session, family_id, user_id):
        """Test creating fixed income (salary)."""
        income = Income(
            family_id=family_id,
            user_id=user_id,
            amount=15000.0,
            source="salary",
            is_fixed=True
        )
        db_session.add(income)
        await db_session.flush()

        assert income.id is not None
        assert income.amount == 15000.0
        assert income.source == "salary"
        assert income.is_fixed is True

    async def test_create_one_time_income(self, db_session, family_id, user_id):
        """Test creating one-time income (gift)."""
        income = Income(
            family_id=family_id,
            user_id=user_id,
            amount=500.0,
            source="gift",
            description="Birthday gift",
            is_fixed=False
        )
        db_session.add(income)
        await db_session.flush()

        assert income.is_fixed is False
        assert income.description == "Birthday gift"


class TestBudgetModel:
    """Tests for Budget model."""

    async def test_create_budget(self, db_session, family_id):
        """Test creating a category budget."""
        budget = Budget(
            family_id=family_id,
            category="dining",
            limit_amount=500.0
        )
        db_session.add(budget)
        await db_session.flush()

        assert budget.id is not None
        assert budget.category == "dining"
        assert budget.limit_amount == 500.0
        assert budget.period == "monthly"

    async def test_budget_default_period(self, db_session, family_id):
        """Test budget defaults to monthly period."""
        budget = Budget(
            family_id=family_id,
            category="vehicle",
            limit_amount=300.0
        )
        db_session.add(budget)
        await db_session.flush()

        assert budget.period == "monthly"


class TestRecurringExpenseModel:
    """Tests for RecurringExpense model."""

    async def test_create_recurring_expense(self, db_session, family_id):
        """Test creating a recurring expense pattern."""
        recurring = RecurringExpense(
            family_id=family_id,
            description="Netflix subscription",
            amount=50.0,
            category="entertainment",
            frequency="monthly",
            day_of_month=15,
            is_active=True
        )
        db_session.add(recurring)
        await db_session.flush()

        assert recurring.id is not None
        assert recurring.frequency == "monthly"
        assert recurring.day_of_month == 15
        assert recurring.is_active is True
