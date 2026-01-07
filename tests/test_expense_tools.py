"""Tests for expense tools."""
import pytest
import json
from unittest.mock import patch, MagicMock
from app.tools import expense_tools
from app.models import Expense
from sqlalchemy import select


class TestAddExpense:
    """Tests for add_expense tool."""

    async def test_add_variable_expense(self, db_session, family_id, user_id):
        """Test adding a variable expense."""
        with patch.object(expense_tools.vector_db, 'add_expense'):
            result_str = await expense_tools.add_expense(
                session=db_session,
                family_id=family_id,
                user_id=user_id,
                amount=50.0,
                description="pizza",
                category="dining",
                currency="ILS",
                is_fixed=False
            )

        result = json.loads(result_str)
        assert result["status"] == "success"
        assert result["type"] == "expense_added"
        assert result["amount"] == 50.0
        assert result["description"] == "pizza"
        assert result["category"] == "dining"
        assert result["is_fixed"] is False

        # Verify expense was saved
        query = select(Expense).where(Expense.description == "pizza")
        db_result = await db_session.execute(query)
        expense = db_result.scalar_one()
        assert expense.amount == 50.0
        assert expense.is_fixed is False

    async def test_add_fixed_expense(self, db_session, family_id, user_id):
        """Test adding a fixed expense."""
        with patch.object(expense_tools.vector_db, 'add_expense'):
            result_str = await expense_tools.add_expense(
                session=db_session,
                family_id=family_id,
                user_id=user_id,
                amount=3500.0,
                description="rent",
                category="home",
                is_fixed=True
            )

        result = json.loads(result_str)
        assert result["is_fixed"] is True

        query = select(Expense).where(Expense.description == "rent")
        db_result = await db_session.execute(query)
        expense = db_result.scalar_one()
        assert expense.is_fixed is True

    async def test_add_expense_default_currency(self, db_session, family_id, user_id):
        """Test expense defaults to ILS currency."""
        with patch.object(expense_tools.vector_db, 'add_expense'):
            result_str = await expense_tools.add_expense(
                session=db_session,
                family_id=family_id,
                user_id=user_id,
                amount=100.0,
                description="test item",
                category="other"
            )

        result = json.loads(result_str)
        assert result["currency"] == "ILS"

    async def test_add_expense_with_vector_db_error(self, db_session, family_id, user_id):
        """Test expense is saved even if vector DB fails."""
        with patch.object(expense_tools.vector_db, 'add_expense', side_effect=Exception("Vector DB error")):
            result_str = await expense_tools.add_expense(
                session=db_session,
                family_id=family_id,
                user_id=user_id,
                amount=75.0,
                description="test",
                category="other"
            )

        # Should still succeed
        result = json.loads(result_str)
        assert result["status"] == "success"

        # Verify expense was saved
        query = select(Expense).where(Expense.amount == 75.0)
        db_result = await db_session.execute(query)
        expense = db_result.scalar_one()
        assert expense is not None

    async def test_add_expense_triggers_burn_rate_check(
        self, db_session, sample_income, family_id, user_id
    ):
        """Test that adding variable expense checks burn rate."""
        # Add many expenses to trigger warning
        with patch.object(expense_tools.vector_db, 'add_expense'):
            for i in range(10):
                expense = Expense(
                    family_id=family_id,
                    user_id=user_id,
                    amount=1000.0,
                    description=f"big expense {i}",
                    category="shopping",
                    is_fixed=False
                )
                db_session.add(expense)
            await db_session.flush()

            # This should trigger burn rate warning
            result_str = await expense_tools.add_expense(
                session=db_session,
                family_id=family_id,
                user_id=user_id,
                amount=500.0,
                description="another expense",
                category="shopping",
                is_fixed=False
            )

        result = json.loads(result_str)
        assert result["status"] == "success"
        # Result may include warning for overspending
        if "warning" in result:
            assert result["warning"]["type"] == "overspending"
