"""Integration tests using real LLM - tests full end-to-end flow."""
import pytest
import sys
from app.database import async_session, init_db
from app.services.agent import agent_service
from app.services.llm_client import llm_client
from app.models import Base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker


def safe_print(text):
    """Print text safely, handling unicode on Windows."""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode('ascii', 'replace').decode('ascii'))


# Use separate test database
TEST_DB_URL = "sqlite+aiosqlite:///./data/test_integration.db"


@pytest.fixture(scope="module")
async def integration_engine():
    """Create integration test database."""
    engine = create_async_engine(
        TEST_DB_URL,
        echo=False,
        connect_args={"check_same_thread": False}
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def integration_session(integration_engine):
    """Create integration test session."""
    async_session_maker = async_sessionmaker(
        integration_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    async with async_session_maker() as session:
        yield session
        await session.commit()


class TestLLMIntegration:
    """End-to-end tests with real LLM."""

    @pytest.fixture
    def family_id(self):
        return "integration-test-family"

    @pytest.fixture
    def user_id(self):
        """Generate unique user ID for each test to avoid session bleed."""
        import uuid
        return f"test-user-{uuid.uuid4().hex[:8]}"

    @pytest.mark.asyncio
    async def test_llm_available(self):
        """Test LLM client is configured and available."""
        assert llm_client.is_available, "LLM not available - check LLM_API_KEY in .env"

    @pytest.mark.asyncio
    async def test_add_expense_flow(self, integration_session, family_id, user_id):
        """Test adding an expense through the agent."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="I spent 50 shekels on pizza"
        )

        safe_print(f"\nAgent response: {response}")

        # Should acknowledge the expense
        assert response is not None
        assert len(response) > 0
        # Response should mention the expense was recorded or ask for clarification
        response_lower = response.lower()
        assert any(word in response_lower for word in ["recorded", "added", "expense", "pizza", "50", "dining"])

    @pytest.mark.asyncio
    async def test_add_income_flow(self, integration_session, family_id, user_id):
        """Test adding income through the agent."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="I received my salary of 15000 shekels"
        )

        safe_print(f"\nAgent response: {response}")

        assert response is not None
        # Check response contains key info (language-agnostic)
        assert "15" in response or "15,000" in response or "15000" in response

    @pytest.mark.asyncio
    async def test_get_financial_summary(self, integration_session, family_id, user_id):
        """Test getting financial summary through the agent."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        # First add some data
        await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="I got 10000 from salary"
        )
        await integration_session.commit()

        await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="spent 100 on groceries"
        )
        await integration_session.commit()

        # Now ask for summary
        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="Show me my financial summary"
        )

        safe_print(f"\nAgent response: {response}")

        assert response is not None
        # Check response has numbers (language-agnostic)
        import re
        has_numbers = bool(re.search(r'\d+', response))
        assert has_numbers, "Financial summary should contain numbers"

    @pytest.mark.asyncio
    async def test_budget_workflow(self, integration_session, family_id, user_id):
        """Test budget suggestion and setting workflow."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        # First add some food expenses for history
        for item in ["pizza 50", "coffee 30", "lunch 45"]:
            await agent_service.process_message(
                db_session=integration_session,
                family_id=family_id,
                user_id=user_id,
                message=f"spent {item}"
            )
            await integration_session.commit()

        # Ask for budget suggestion
        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="Suggest a budget for food"
        )

        safe_print(f"\nBudget suggestion: {response}")

        assert response is not None
        # Budget suggestion should contain numbers
        import re
        has_numbers = bool(re.search(r'\d+', response))
        assert has_numbers, "Budget suggestion should contain numbers"

    @pytest.mark.asyncio
    async def test_expense_report(self, integration_session, family_id, user_id):
        """Test getting expense report."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        # Add a few expenses
        await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="paid 200 for electricity bill"
        )
        await integration_session.commit()

        # Ask for report
        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="Show me my expenses this month"
        )

        safe_print(f"\nExpense report: {response}")

        assert response is not None
        # Response should exist and have content
        assert len(response) > 10, "Expense report should have content"

    @pytest.mark.asyncio
    async def test_conversation_context(self, integration_session, family_id, user_id):
        """Test that agent maintains conversation context."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        # First message
        response1 = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="I spent 80 on a taxi"
        )
        await integration_session.commit()
        safe_print(f"\nFirst response: {response1}")

        # Follow-up question
        response2 = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="How much have I spent on transport?"
        )
        safe_print(f"\nFollow-up response: {response2}")

        assert response2 is not None
        # Should reference transport spending
        response_lower = response2.lower()
        assert any(word in response_lower for word in ["transport", "taxi", "80", "spent"])


    @pytest.mark.asyncio
    async def test_hebrew_response(self, integration_session, family_id, user_id):
        """Test that agent responds in Hebrew when user writes in Hebrew."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="הוצאתי 50 שקל על פיצה"
        )

        safe_print(f"\nHebrew response: {response}")

        assert response is not None
        # Check for Hebrew characters in response
        has_hebrew = any('\u0590' <= c <= '\u05FF' for c in response)
        assert has_hebrew, "Response should contain Hebrew characters"

    @pytest.mark.asyncio
    async def test_hebrew_financial_summary(self, integration_session, family_id, user_id):
        """Test that financial summary is returned in Hebrew."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        # First add some data
        await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="קיבלתי משכורת 10000 שקל"
        )
        await integration_session.commit()

        # Ask for summary in Hebrew
        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="תראה לי סיכום פיננסי"
        )

        safe_print(f"\nHebrew financial summary: {response}")

        assert response is not None
        has_hebrew = any('\u0590' <= c <= '\u05FF' for c in response)
        assert has_hebrew, "Financial summary should be in Hebrew"

    @pytest.mark.asyncio
    async def test_english_response(self, integration_session, family_id, user_id):
        """Test that agent responds in English when user writes in English."""
        if not llm_client.is_available:
            pytest.skip("LLM not available")

        response = await agent_service.process_message(
            db_session=integration_session,
            family_id=family_id,
            user_id=user_id,
            message="I spent 25 dollars on lunch"
        )

        safe_print(f"\nEnglish response: {response}")

        assert response is not None
        # Response should be primarily ASCII/English
        response_lower = response.lower()
        assert any(word in response_lower for word in ["recorded", "added", "lunch", "25", "dining"])


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
