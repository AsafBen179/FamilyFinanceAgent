from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    whatsapp_id = Column(String, unique=True, nullable=False)
    family_id = Column(String, ForeignKey("families.id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
