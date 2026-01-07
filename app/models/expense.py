"""Expense model with fixed/recurring support."""
from sqlalchemy import Column, String, Float, DateTime, Integer, Boolean, ForeignKey
from sqlalchemy.sql import func
from app.models.base import Base


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    family_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="ILS")
    description = Column(String)
    category = Column(String)
    raw_text = Column(String)
    timestamp = Column(DateTime, server_default=func.now())

    # Financial classification
    is_fixed = Column(Boolean, default=False)  # Fixed expense (rent, subscriptions)
    is_recurring = Column(Boolean, default=False)  # Part of a recurring pattern
    recurring_id = Column(Integer, ForeignKey("recurring_expenses.id"), nullable=True)
