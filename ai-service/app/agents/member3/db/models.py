"""
Member 3 — SQLAlchemy models for authorities, timelines, SLA, notifications.

Tables align with database/schema.sql extensions in
database/seeds/member3_authority_directory.sql
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class AuthorityDirectory(Base):
    __tablename__ = "authority_directory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_type = Column(String(64), nullable=False, index=True)
    authority_type = Column(String(64), nullable=False)
    name = Column(String(255), nullable=False)
    district = Column(String(100), nullable=False, index=True)
    state = Column(String(100), nullable=False, index=True)
    address = Column(Text)
    phone = Column(String(50))
    email = Column(String(255))
    jurisdiction = Column(String(255))
    latitude = Column(Float)
    longitude = Column(Float)
    is_active = Column(Boolean, default=True)


class CaseTimelineRow(Base):
    __tablename__ = "member3_case_timeline"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(64), nullable=False, index=True)
    state = Column(String(100), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    actor = Column(String(100), default="system")
    notes = Column(Text)


class CaseTrackingMeta(Base):
    __tablename__ = "member3_case_tracking_meta"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(64), nullable=False, unique=True, index=True)
    current_state = Column(String(100))
    next_deadline = Column(DateTime)
    sla_status = Column(String(32), default="on_track")
    escalation_count = Column(Integer, default=0)
    case_type = Column(String(64))
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SlaConfig(Base):
    __tablename__ = "member3_sla_config"
    __table_args__ = (UniqueConstraint("case_type", name="uq_sla_case_type"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_type = Column(String(64), nullable=False)
    response_days = Column(Integer, nullable=False, default=30)
    reminder_days_before = Column(Integer, nullable=False, default=3)
    description = Column(Text)


class NotificationLog(Base):
    __tablename__ = "member3_notification_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(64), nullable=False, index=True)
    channel = Column(String(32), nullable=False)
    language = Column(String(8), default="en")
    message = Column(Text)
    explanation_of = Column(String(64))
    delivery_status = Column(String(32), default="queued")
    sent_at = Column(DateTime, default=datetime.utcnow)
