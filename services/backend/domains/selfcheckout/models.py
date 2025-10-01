# domains/self_checkout/models.py
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from core.db import Base

class SCProduct(Base):
    __tablename__ = "sc_product"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(Text, nullable=False, unique=True)
    name = Column(Text, nullable=False)
    unit_price_cents = Column(Integer, nullable=False)

class SCSession(Base):
    __tablename__ = "sc_session"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(String, nullable=False, default="open")
    started_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=True)

    items = relationship("SCLineItem", back_populates="session", cascade="all, delete-orphan")

class SCLineItem(Base):
    __tablename__ = "sc_line_item"
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sc_session.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("sc_product.id"), nullable=False)
    unit_price_cents = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False, default=1)

    session = relationship("SCSession", back_populates="items")
    product = relationship("SCProduct")

    __table_args__ = (UniqueConstraint("session_id", "product_id", name="uq_session_product"),)

class SCEvent(Base):
    __tablename__ = "sc_event"
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sc_session.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String, nullable=False)
    source = Column(String, nullable=False)
    idempotency_key = Column(Text, nullable=True)
    payload = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

class SCStation(Base):
    __tablename__ = "sc_station"
    # identificador legible de la estación, p.ej. "caja-01"
    id = Column(String, primary_key=True)
    # sesión actualmente asociada a esta estación (nullable)
    current_session_id = Column(UUID(as_uuid=True), ForeignKey("sc_session.id", ondelete="SET NULL"), nullable=True)
