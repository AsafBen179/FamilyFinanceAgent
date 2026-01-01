from sqlalchemy import Column, String, Float, DateTime, Integer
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
