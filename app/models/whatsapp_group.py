from sqlalchemy import Column, String, DateTime, Integer
from sqlalchemy.sql import func
from app.models.base import Base


class WhatsAppGroup(Base):
    __tablename__ = "whatsapp_groups"

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_id = Column(String, unique=True, nullable=False)
    family_id = Column(String, nullable=False)
    name = Column(String)
    created_at = Column(DateTime, server_default=func.now())
