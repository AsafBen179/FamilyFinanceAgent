"""Income model for tracking money coming in."""
from sqlalchemy import Column, String, Float, DateTime, Integer, Boolean
from sqlalchemy.sql import func
from app.models.base import Base


class Income(Base):
    __tablename__ = "incomes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    family_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="ILS")
    source = Column(String)  # "salary", "freelance", "gift", etc.
    description = Column(String)
    timestamp = Column(DateTime, server_default=func.now())

    is_fixed = Column(Boolean, default=True)  # Regular income (salary) vs one-time
