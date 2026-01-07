"""Tests for report tools."""
import pytest
import json
from datetime import datetime
from app.tools import report_tools


class TestGetExpensesReport:
    """Tests for get_expenses_report tool."""

    async def test_get_report_current_month(self, db_session, sample_expenses, family_id):
        """Test getting expenses report for current month."""
        result_str = await report_tools.get_expenses_report(
            session=db_session,
            family_id=family_id
        )

        result = json.loads(result_str)
        assert result["type"] == "expenses_report"
        assert result["has_data"] is True
        assert "categories" in result
        assert "total" in result
        assert result["currency"] == "ILS"

    async def test_get_report_specific_month(self, db_session, sample_expenses, family_id):
        """Test getting expenses report for specific month."""
        now = datetime.utcnow()
        result_str = await report_tools.get_expenses_report(
            session=db_session,
            family_id=family_id,
            month=now.month,
            year=now.year
        )

        result = json.loads(result_str)
        assert result["type"] == "expenses_report"
        assert result["month"] == now.month
        assert result["year"] == now.year

    async def test_get_report_filter_by_category(self, db_session, sample_expenses, family_id):
        """Test filtering report by category."""
        result_str = await report_tools.get_expenses_report(
            session=db_session,
            family_id=family_id,
            category="dining"
        )

        result = json.loads(result_str)
        assert result["type"] == "expenses_report"
        assert result["filter_category"] == "dining"

    async def test_get_report_no_expenses(self, db_session, family_id):
        """Test report when no expenses exist."""
        result_str = await report_tools.get_expenses_report(
            session=db_session,
            family_id=family_id,
            month=1,
            year=2020  # No data for this period
        )

        result = json.loads(result_str)
        assert result["type"] == "expenses_report"
        assert result["has_data"] is False
        assert len(result["categories"]) == 0


class TestGetCategorySummary:
    """Tests for get_category_summary tool."""

    async def test_get_category_summary(self, db_session, sample_expenses, family_id):
        """Test getting category summary."""
        result_str = await report_tools.get_category_summary(
            session=db_session,
            family_id=family_id,
            category="dining",
            months_back=1
        )

        result = json.loads(result_str)
        assert result["type"] == "category_summary"
        assert result["category"] == "dining"
        assert "months" in result
        assert "average" in result

    async def test_get_category_summary_multiple_months(
        self, db_session, sample_expenses, family_id
    ):
        """Test category summary across multiple months."""
        result_str = await report_tools.get_category_summary(
            session=db_session,
            family_id=family_id,
            category="vehicle",
            months_back=3
        )

        result = json.loads(result_str)
        assert result["type"] == "category_summary"
        assert result["months_back"] == 3
        assert len(result["months"]) == 3

    async def test_get_category_summary_invalid_category(self, db_session, family_id):
        """Test category summary with invalid category."""
        result_str = await report_tools.get_category_summary(
            session=db_session,
            family_id=family_id,
            category="invalid_category",
            months_back=1
        )

        result = json.loads(result_str)
        assert result["type"] == "category_summary"
        assert result.get("error") == "invalid_category"
        assert "valid_categories" in result
