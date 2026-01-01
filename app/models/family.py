from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
from app.models.base import Base


class Family(Base):
    __tablename__ = "families"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
