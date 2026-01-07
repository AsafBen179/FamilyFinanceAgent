"""Tests for financial tools."""
import pytest
import json
from app.tools import financial_tools
from app.models import Income, Budget


class TestAddIncome:
    """Tests for add_income tool."""

    async def test_add_fixed_income(self, db_session, family_id, user_id):
        """Test adding fixed income (salary)."""
        result_str = await financial_tools.add_income(
            session=db_session,
            family_id=family_id,
            user_id=user_id,
            amount=15000.0,
            source="salary",
            is_fixed=True
        )

        result = json.loads(result_str)
        assert result["status"] == "success"
        assert result["type"] == "income_added"
        assert result["amount"] == 15000.0
        assert result["source"] == "salary"
        assert result["is_fixed"] is True

    async def test_add_one_time_income(self, db_session, family_id, user_id):
        """Test adding one-time income."""
        result_str = await financial_tools.add_income(
            session=db_session,
            family_id=family_id,
            user_id=user_id,
            amount=500.0,
            source="freelance",
            is_fixed=False,
            description="Website project"
        )

        result = json.loads(result_str)
        assert result["status"] == "success"
        assert result["amount"] == 500.0
        assert result["source"] == "freelance"
        assert result["is_fixed"] is False


class TestGetFinancialSummary:
    """Tests for get_financial_summary tool."""

    async def test_get_summary(self, db_session, sample_expenses, sample_income, family_id):
        """Test getting financial summary."""
        result_str = await financial_tools.get_financial_summary(
            session=db_session,
            family_id=family_id
        )

        result = json.loads(result_str)
        assert result["type"] == "financial_summary"
        assert "income" in result
        assert "fixed_expenses" in result
        assert "disposable_income" in result
        assert "remaining" in result
        assert result["currency"] == "ILS"


class TestSuggestBudget:
    """Tests for suggest_budget tool."""

    async def test_suggest_budget(self, db_session, sample_expenses, family_id):
        """Test budget suggestion."""
        result_str = await financial_tools.suggest_budget(
            session=db_session,
            family_id=family_id,
            category="dining"
        )

        result = json.loads(result_str)
        assert result["type"] == "budget_suggestion"
        assert result["category"] == "dining"
        assert "average_spending" in result
        assert "suggested_limit" in result
        assert "months_analyzed" in result


class TestSetBudget:
    """Tests for set_budget tool."""

    async def test_set_budget(self, db_session, family_id):
        """Test setting a budget."""
        result_str = await financial_tools.set_budget(
            session=db_session,
            family_id=family_id,
            category="dining",
            limit_amount=500.0
        )

        result = json.loads(result_str)
        assert result["status"] == "success"
        assert result["type"] == "budget_set"
        assert result["category"] == "dining"
        assert result["limit_amount"] == 500.0


class TestCheckBudget:
    """Tests for check_budget tool."""

    async def test_check_budget_with_budget(
        self, db_session, sample_expenses, sample_budget, family_id
    ):
        """Test checking budget status."""
        result_str = await financial_tools.check_budget(
            session=db_session,
            family_id=family_id,
            category="dining"
        )

        result = json.loads(result_str)
        assert result["type"] == "budget_status"
        assert result["category"] == "dining"
        assert result["has_budget"] is True
        assert "limit" in result
        assert "spent" in result
        assert "remaining" in result

    async def test_check_budget_no_budget(self, db_session, family_id):
        """Test checking budget when none is set."""
        result_str = await financial_tools.check_budget(
            session=db_session,
            family_id=family_id,
            category="shopping"
        )

        result = json.loads(result_str)
        assert result["type"] == "budget_status"
        assert result["category"] == "shopping"
        assert result["has_budget"] is False


class TestGetBurnRate:
    """Tests for get_burn_rate tool."""

    async def test_get_burn_rate(self, db_session, sample_expenses, sample_income, family_id):
        """Test getting burn rate."""
        result_str = await financial_tools.get_burn_rate(
            session=db_session,
            family_id=family_id
        )

        result = json.loads(result_str)
        assert result["type"] == "burn_rate"
        assert "status" in result
        assert "daily_rate" in result
        assert "projected_total" in result
