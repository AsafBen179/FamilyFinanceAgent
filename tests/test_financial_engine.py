"""Tests for financial engine calculations."""
import pytest
from datetime import datetime
from app.services.financial_engine import FinancialEngine
from app.models import Expense, Income, Budget


class TestFinancialEngine:
    """Tests for FinancialEngine service."""

    @pytest.fixture
    def fin_engine(self):
        """Create financial engine instance."""
        return FinancialEngine()

    async def test_get_monthly_income(self, fin_engine, db_session, sample_income, family_id):
        """Test getting monthly income."""
        now = datetime.utcnow()
        income = await fin_engine.get_monthly_income(
            db_session, family_id, now.month, now.year
        )
        assert income == 15000.0

    async def test_get_monthly_income_no_data(self, fin_engine, db_session, family_id):
        """Test getting income when no data exists."""
        income = await fin_engine.get_monthly_income(db_session, family_id, 1, 2020)
        assert income == 0.0

    async def test_get_fixed_expenses(self, fin_engine, db_session, sample_expenses, family_id):
        """Test getting fixed expenses."""
        now = datetime.utcnow()
        fixed = await fin_engine.get_fixed_expenses(
            db_session, family_id, now.month, now.year
        )
        # rent (3500) + netflix (50) + gym (100) = 3650
        assert fixed == 3650.0

    async def test_get_variable_expenses(self, fin_engine, db_session, sample_expenses, family_id):
        """Test getting variable expenses."""
        now = datetime.utcnow()
        variable = await fin_engine.get_variable_expenses(
            db_session, family_id, now.month, now.year
        )
        # pizza (50) + taxi (30) + groceries (120) + movie (80) + coffee (45) = 325
        assert variable == 325.0

    async def test_calculate_disposable_income(
        self, fin_engine, db_session, sample_expenses, sample_income, family_id
    ):
        """Test disposable income calculation."""
        result = await fin_engine.calculate_disposable_income(db_session, family_id)

        assert result["income"] == 15000.0
        assert result["fixed_expenses"] == 3650.0
        assert result["disposable_income"] == 11350.0  # 15000 - 3650
        assert result["variable_spent"] == 325.0
        assert result["remaining"] == 11025.0  # 11350 - 325

    async def test_suggest_budget_limit(self, fin_engine, db_session, sample_expenses, family_id):
        """Test budget suggestion based on history."""
        suggestion = await fin_engine.suggest_budget_limit(
            db_session, family_id, "dining", months_back=1
        )

        assert suggestion["category"] == "dining"
        assert suggestion["average"] == 95.0  # pizza 50 + coffee 45
        assert suggestion["suggested_limit"] == 104.5  # 95 * 1.1 (10% buffer)

    async def test_set_and_get_budget(self, fin_engine, db_session, family_id):
        """Test setting and getting a budget."""
        # Set budget
        budget = await fin_engine.set_category_budget(
            db_session, family_id, "dining", 500.0
        )
        assert budget.limit_amount == 500.0

        # Get budget
        retrieved = await fin_engine.get_category_budget(db_session, family_id, "dining")
        assert retrieved is not None
        assert retrieved.limit_amount == 500.0

    async def test_update_existing_budget(self, fin_engine, db_session, family_id):
        """Test updating an existing budget."""
        # Create initial budget
        await fin_engine.set_category_budget(db_session, family_id, "dining", 500.0)

        # Update it
        updated = await fin_engine.set_category_budget(db_session, family_id, "dining", 600.0)
        assert updated.limit_amount == 600.0

        # Verify only one budget exists
        budget = await fin_engine.get_category_budget(db_session, family_id, "dining")
        assert budget.limit_amount == 600.0

    async def test_check_budget_status_under_budget(
        self, fin_engine, db_session, sample_expenses, sample_budget, family_id
    ):
        """Test budget status when under budget."""
        status = await fin_engine.check_budget_status(db_session, family_id, "dining")

        assert status is not None
        assert status["category"] == "dining"
        assert status["limit"] == 500.0
        assert status["spent"] == 95.0  # pizza 50 + coffee 45
        assert status["remaining"] == 405.0
        assert status["over_budget"] is False

    async def test_check_budget_status_over_budget(self, fin_engine, db_session, family_id, user_id):
        """Test budget status when over budget."""
        # Create small budget
        await fin_engine.set_category_budget(db_session, family_id, "dining", 50.0)

        # Add expenses exceeding budget
        expense = Expense(
            family_id=family_id,
            user_id=user_id,
            amount=100.0,
            description="expensive meal",
            category="dining",
            is_fixed=False
        )
        db_session.add(expense)
        await db_session.flush()

        status = await fin_engine.check_budget_status(db_session, family_id, "dining")

        assert status["over_budget"] is True
        assert status["remaining"] < 0

    async def test_check_budget_no_budget_set(self, fin_engine, db_session, family_id):
        """Test checking status when no budget is set."""
        status = await fin_engine.check_budget_status(db_session, family_id, "shopping")
        assert status is None

    async def test_calculate_burn_rate_on_track(
        self, fin_engine, db_session, sample_expenses, sample_income, family_id
    ):
        """Test burn rate when spending is on track."""
        result = await fin_engine.calculate_burn_rate(db_session, family_id)

        assert "daily_rate" in result
        assert "projected_total" in result
        assert result["status"] in ["ok", "warning"]

    async def test_calculate_burn_rate_no_spending(self, fin_engine, db_session, family_id):
        """Test burn rate with no spending data."""
        result = await fin_engine.calculate_burn_rate(db_session, family_id)
        assert result["status"] == "ok"
        assert result["message"] == "Not enough data"
