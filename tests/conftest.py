"""Shared test fixtures."""
import pytest
import asyncio
import os
import tempfile
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models import Base, Expense, Income, Budget, Family, User

# Use in-memory SQLite for tests
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DB_URL,
        echo=False,
        connect_args={"check_same_thread": False}
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(engine):
    """Create test database session."""
    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
def family_id():
    """Test family ID."""
    return "test-family-123"


@pytest.fixture
def user_id():
    """Test user ID."""
    return "test-user-456"


@pytest.fixture
async def sample_expenses(db_session, family_id, user_id):
    """Create sample expenses for testing."""
    from datetime import datetime, timedelta

    expenses = []
    now = datetime.utcnow()

    # Variable expenses
    variable_data = [
        (50.0, "pizza", "dining", False),
        (30.0, "taxi", "vehicle", False),
        (120.0, "groceries", "groceries", False),
        (80.0, "movie tickets", "entertainment", False),
        (45.0, "coffee", "dining", False),
    ]

    for amount, desc, cat, is_fixed in variable_data:
        expense = Expense(
            family_id=family_id,
            user_id=user_id,
            amount=amount,
            currency="ILS",
            description=desc,
            category=cat,
            is_fixed=is_fixed,
            timestamp=now - timedelta(days=len(expenses))
        )
        db_session.add(expense)
        expenses.append(expense)

    # Fixed expenses
    fixed_data = [
        (3500.0, "rent", "home", True),
        (50.0, "netflix", "subscriptions", True),
        (100.0, "gym membership", "fitness", True),
    ]

    for amount, desc, cat, is_fixed in fixed_data:
        expense = Expense(
            family_id=family_id,
            user_id=user_id,
            amount=amount,
            currency="ILS",
            description=desc,
            category=cat,
            is_fixed=is_fixed,
            timestamp=now
        )
        db_session.add(expense)
        expenses.append(expense)

    await db_session.flush()
    return expenses


@pytest.fixture
async def sample_income(db_session, family_id, user_id):
    """Create sample income for testing."""
    income = Income(
        family_id=family_id,
        user_id=user_id,
        amount=15000.0,
        currency="ILS",
        source="salary",
        description="Monthly salary",
        is_fixed=True
    )
    db_session.add(income)
    await db_session.flush()
    return income


@pytest.fixture
async def sample_budget(db_session, family_id):
    """Create sample budget for testing."""
    budget = Budget(
        family_id=family_id,
        category="dining",
        limit_amount=500.0,
        currency="ILS"
    )
    db_session.add(budget)
    await db_session.flush()
    return budget
