"""Recurring expense patterns (rent, subscriptions, etc.)."""
from sqlalchemy import Column, String, Float, Integer, Boolean
from app.models.base import Base


class RecurringExpense(Base):
    __tablename__ = "recurring_expenses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    family_id = Column(String, nullable=False)
    description = Column(String, nullable=False)  # "Rent", "Netflix", etc.
    amount = Column(Float, nullable=False)
    currency = Column(String, default="ILS")
    category = Column(String)
    frequency = Column(String, default="monthly")  # monthly, weekly, yearly
    day_of_month = Column(Integer)  # 1-31, when it's due
    is_active = Column(Boolean, default=True)
