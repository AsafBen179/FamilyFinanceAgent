"""Budget model for category spending limits."""
from sqlalchemy import Column, String, Float, Integer
from app.models.base import Base


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    family_id = Column(String, nullable=False)
    category = Column(String, nullable=False)  # food, transport, etc.
    limit_amount = Column(Float, nullable=False)
    currency = Column(String, default="ILS")
    period = Column(String, default="monthly")  # monthly, weekly
