"""
SQLAlchemy ORM Models (`backend/app/database/models.py`).

Tables:
  - users
  - sessions
  - behaviour_events
  - predictions
  - security_events
  - model_metrics
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from backend.app.database.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(160), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="user", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    sessions = relationship("VisitorSession", back_populates="user")


class VisitorSession(Base):
    __tablename__ = "sessions"

    session_id = Column(String(64), primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    session_token_hash = Column(String(128), nullable=False)
    status = Column(String(24), default="ACTIVE", nullable=False, index=True)  # ACTIVE, CHALLENGED, BLOCKED, ENDED
    trust_score = Column(Float, default=85.0, nullable=False)
    risk_category = Column(String(32), default="TRUSTED_HUMAN", nullable=False)
    human_probability = Column(Float, default=0.85, nullable=False)
    bot_probability = Column(Float, default=0.15, nullable=False)
    confidence_level = Column(Float, default=0.15, nullable=False)
    observation_count = Column(Integer, default=0, nullable=False)
    request_count = Column(Integer, default=0, nullable=False)
    admin_override = Column(Boolean, default=False, nullable=False)
    override_reason = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(255), nullable=True)
    consent_acknowledged = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    user = relationship("User", back_populates="sessions")
    events = relationship("BehaviourEvent", back_populates="session", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="session", cascade="all, delete-orphan")
    security_events = relationship("SecurityEvent", back_populates="session", cascade="all, delete-orphan")


class BehaviourEvent(Base):
    __tablename__ = "behaviour_events"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), ForeignKey("sessions.session_id"), nullable=False, index=True)
    modality = Column(String(24), nullable=False, index=True)  # mouse, keyboard, browser
    event_type = Column(String(32), nullable=False)
    timestamp_ms = Column(Float, nullable=False)
    payload_json = Column(Text, nullable=False)  # Timing & coords only; zero text/passwords
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("VisitorSession", back_populates="events")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), ForeignKey("sessions.session_id"), nullable=False, index=True)
    human_probability = Column(Float, nullable=False)
    bot_probability = Column(Float, nullable=False)
    suspicion_score = Column(Float, nullable=False)
    trust_score = Column(Float, nullable=False)
    confidence_level = Column(Float, nullable=False)
    risk_category = Column(String(32), nullable=False)
    security_action = Column(String(24), nullable=False)
    detection_reason = Column(Text, nullable=False)
    mouse_prob = Column(Float, nullable=True)
    keyboard_prob = Column(Float, nullable=True)
    browser_prob = Column(Float, nullable=True)
    anomaly_prob = Column(Float, nullable=True)
    inference_time_ms = Column(Float, nullable=False)
    feature_summary_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("VisitorSession", back_populates="predictions")


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), ForeignKey("sessions.session_id"), nullable=False, index=True)
    event_type = Column(String(48), nullable=False, index=True)
    severity = Column(String(16), nullable=False)  # INFO, MEDIUM, HIGH, CRITICAL
    description = Column(Text, nullable=False)
    action_taken = Column(String(32), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("VisitorSession", back_populates="security_events")


class ModelMetric(Base):
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(64), unique=True, nullable=False)
    accuracy = Column(Float, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    roc_auc = Column(Float, nullable=False)
    fpr = Column(Float, nullable=False)
    fnr = Column(Float, nullable=False)
    inference_ms = Column(Float, default=0.0, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
