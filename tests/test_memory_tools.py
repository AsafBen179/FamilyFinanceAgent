"""Tests for memory tools (vector search)."""
import pytest
import json
from unittest.mock import patch, MagicMock
from app.tools import memory_tools
from app.services.vector_db import ExpenseMatch


class TestSearchSimilarExpenses:
    """Tests for search_similar_expenses tool."""

    def test_search_similar_with_results(self):
        """Test searching for similar expenses."""
        mock_matches = [
            ExpenseMatch(text="pizza delivery", category="dining", amount=50.0, distance=0.1),
            ExpenseMatch(text="pizza hut", category="dining", amount=45.0, distance=0.2),
        ]

        with patch.object(memory_tools.vector_db, 'search_similar', return_value=mock_matches):
            result_str = memory_tools.search_similar_expenses(query="pizza", limit=5)

        result = json.loads(result_str)
        assert result["type"] == "similar_expenses"
        assert result["query"] == "pizza"
        assert result["has_results"] is True
        assert len(result["results"]) == 2
        assert result["results"][0]["text"] == "pizza delivery"
        assert result["results"][0]["category"] == "dining"

    def test_search_similar_no_results(self):
        """Test search when no similar expenses found."""
        with patch.object(memory_tools.vector_db, 'search_similar', return_value=[]):
            result_str = memory_tools.search_similar_expenses(query="spaceship", limit=5)

        result = json.loads(result_str)
        assert result["type"] == "similar_expenses"
        assert result["has_results"] is False
        assert len(result["results"]) == 0

    def test_search_similar_default_limit(self):
        """Test search uses default limit."""
        with patch.object(memory_tools.vector_db, 'search_similar', return_value=[]) as mock:
            memory_tools.search_similar_expenses(query="test")
            mock.assert_called_once_with("test", limit=5)

    def test_search_similar_custom_limit(self):
        """Test search with custom limit."""
        with patch.object(memory_tools.vector_db, 'search_similar', return_value=[]) as mock:
            memory_tools.search_similar_expenses(query="test", limit=10)
            mock.assert_called_once_with("test", limit=10)
