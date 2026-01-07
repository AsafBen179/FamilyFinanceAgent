"""Tests for agent service."""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from app.services.agent import AgentService, ChatSession, SYSTEM_PROMPT


class TestChatSession:
    """Tests for ChatSession class."""

    def test_init_creates_system_message(self):
        """Test session starts with system message."""
        session = ChatSession()
        messages = session.get()

        assert len(messages) == 1
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == SYSTEM_PROMPT

    def test_add_user_message(self):
        """Test adding user message."""
        session = ChatSession()
        session.add_user("Hello")

        messages = session.get()
        assert len(messages) == 2
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "Hello"

    def test_add_assistant_message(self):
        """Test adding assistant message."""
        session = ChatSession()
        session.add_assistant("Hi there!")

        messages = session.get()
        assert len(messages) == 2
        assert messages[1]["role"] == "assistant"
        assert messages[1]["content"] == "Hi there!"

    def test_add_tool_call(self):
        """Test adding tool call message."""
        session = ChatSession()
        session.add_tool_call("call_123", "add_expense", '{"amount": 50}')

        messages = session.get()
        assert len(messages) == 2
        assert messages[1]["role"] == "assistant"
        assert messages[1]["tool_calls"][0]["id"] == "call_123"
        assert messages[1]["tool_calls"][0]["function"]["name"] == "add_expense"

    def test_add_tool_result(self):
        """Test adding tool result message."""
        session = ChatSession()
        session.add_tool_result("call_123", "Expense recorded")

        messages = session.get()
        assert len(messages) == 2
        assert messages[1]["role"] == "tool"
        assert messages[1]["tool_call_id"] == "call_123"
        assert messages[1]["content"] == "Expense recorded"

    def test_max_messages_limit(self):
        """Test message history is limited."""
        session = ChatSession(max_messages=5)

        # Add more than max messages
        for i in range(10):
            session.add_user(f"Message {i}")

        messages = session.get()
        # Should have system + last 5 messages
        assert len(messages) == 6
        assert messages[0]["role"] == "system"

    def test_get_returns_copy(self):
        """Test get returns a copy of messages."""
        session = ChatSession()
        messages1 = session.get()
        messages2 = session.get()

        assert messages1 is not messages2
        assert messages1 == messages2


class TestAgentService:
    """Tests for AgentService class."""

    @pytest.fixture
    def agent(self):
        """Create agent service instance."""
        return AgentService()

    def test_get_session_creates_new(self, agent):
        """Test getting session creates new if not exists."""
        session = agent._get_session("family1", "user1")
        assert session is not None
        assert isinstance(session, ChatSession)

    def test_get_session_returns_existing(self, agent):
        """Test getting session returns existing one."""
        session1 = agent._get_session("family1", "user1")
        session2 = agent._get_session("family1", "user1")
        assert session1 is session2

    def test_different_users_different_sessions(self, agent):
        """Test different users get different sessions."""
        session1 = agent._get_session("family1", "user1")
        session2 = agent._get_session("family1", "user2")
        assert session1 is not session2

    async def test_process_message_no_llm(self, agent, db_session, family_id, user_id):
        """Test processing message when LLM is unavailable."""
        with patch('app.services.agent.llm_client') as mock_llm:
            mock_llm.is_available = False

            result = await agent.process_message(
                db_session, family_id, user_id, "Hello"
            )

        assert "not available" in result.lower()

    async def test_execute_tool_add_expense(self, agent, db_session, family_id, user_id):
        """Test executing add_expense tool."""
        with patch('app.services.agent.expense_tools.add_expense', new_callable=AsyncMock) as mock:
            mock.return_value = "Recorded: 50 ILS for pizza [food]"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "add_expense",
                {"amount": 50, "description": "pizza", "category": "dining"}
            )

        assert "Recorded" in result
        mock.assert_called_once()

    async def test_execute_tool_add_income(self, agent, db_session, family_id, user_id):
        """Test executing add_income tool."""
        with patch('app.services.agent.financial_tools.add_income', new_callable=AsyncMock) as mock:
            mock.return_value = "Recorded fixed income: 15000 ILS from salary"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "add_income",
                {"amount": 15000, "source": "salary", "is_fixed": True}
            )

        assert "income" in result.lower()

    async def test_execute_tool_get_financial_summary(self, agent, db_session, family_id, user_id):
        """Test executing get_financial_summary tool."""
        with patch('app.services.agent.financial_tools.get_financial_summary', new_callable=AsyncMock) as mock:
            mock.return_value = "Financial Summary (this month):\n  Income: 15000.00 ILS"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "get_financial_summary",
                {}
            )

        assert "Financial Summary" in result

    async def test_execute_tool_suggest_budget(self, agent, db_session, family_id, user_id):
        """Test executing suggest_budget tool."""
        with patch('app.services.agent.financial_tools.suggest_budget', new_callable=AsyncMock) as mock:
            mock.return_value = "Budget suggestion for food:\n  Suggested limit: 500.00 ILS"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "suggest_budget",
                {"category": "dining"}
            )

        assert "Budget suggestion" in result

    async def test_execute_tool_set_budget(self, agent, db_session, family_id, user_id):
        """Test executing set_budget tool."""
        with patch('app.services.agent.financial_tools.set_budget', new_callable=AsyncMock) as mock:
            mock.return_value = "Budget set: food limit is now 500.00 ILS/month"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "set_budget",
                {"category": "dining", "limit_amount": 500}
            )

        assert "Budget set" in result

    async def test_execute_tool_check_budget(self, agent, db_session, family_id, user_id):
        """Test executing check_budget tool."""
        with patch('app.services.agent.financial_tools.check_budget', new_callable=AsyncMock) as mock:
            mock.return_value = "Budget status for dining:\n  Limit: 500.00 ILS\n  Spent: 95.00 ILS"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "check_budget",
                {"category": "dining"}
            )

        assert "Budget status" in result

    async def test_execute_tool_get_burn_rate(self, agent, db_session, family_id, user_id):
        """Test executing get_burn_rate tool."""
        with patch('app.services.agent.financial_tools.get_burn_rate', new_callable=AsyncMock) as mock:
            mock.return_value = "Spending on track:\n  Daily rate: 100.00 ILS/day"

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "get_burn_rate",
                {}
            )

        assert "Daily rate" in result or "Spending" in result

    async def test_execute_tool_unknown(self, agent, db_session, family_id, user_id):
        """Test executing unknown tool."""
        result = await agent._execute_tool(
            db_session, family_id, user_id,
            "unknown_tool",
            {}
        )

        assert "Unknown tool" in result

    async def test_execute_tool_handles_error(self, agent, db_session, family_id, user_id):
        """Test tool execution handles errors gracefully."""
        with patch('app.services.agent.expense_tools.add_expense', new_callable=AsyncMock) as mock:
            mock.side_effect = Exception("Database error")

            result = await agent._execute_tool(
                db_session, family_id, user_id,
                "add_expense",
                {"amount": 50, "description": "test", "category": "dining"}
            )

        assert "Error" in result
