"""
Session & AI Inference Orchestration Service (`backend/app/services/session_service.py`).

Handles session creation, privacy-safe event persistence, sliding-window AI prediction,
active-defence escalation (CHALLENGE / BLOCK + token revocation), retention cleanup,
and syncing evaluation metrics into the database.
"""

import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ai.inference.predictor import PredictionResult, predictor
from backend.app.database.models import (
    BehaviourEvent,
    ModelMetric,
    Prediction,
    SecurityEvent,
    User,
    VisitorSession,
)
from backend.app.models.schemas import BehaviourEventIn
from backend.app.security.auth import hash_password, hash_token
from backend.app.security.defence import record_security_event
from core.model_manager import model_manager
from core.system_config import config


def seed_initial_data(db: Session) -> None:
    """Create default admin/demo user accounts if empty and sync trained model metrics."""
    if db.query(User).count() == 0:
        admin = User(
            username="admin",
            email="admin@traceguard.local",
            hashed_password=hash_password("TraceGuardAdmin!2026"),
            role="admin",
        )
        demo_user = User(
            username="analyst",
            email="analyst@traceguard.local",
            hashed_password=hash_password("TraceGuardUser!2026"),
            role="user",
        )
        db.add_all([admin, demo_user])
        db.commit()

    eval_data = model_manager.get_evaluation_metrics()
    models_dict = eval_data.get("models", {})
    for model_name, met in models_dict.items():
        if not met or "accuracy" not in met:
            continue
        existing = db.query(ModelMetric).filter(ModelMetric.model_name == model_name).first()
        lat = float(
            met.get("inference_ms_per_window", met.get("inference_ms_per_slice", 0.0))
        )
        if existing:
            existing.accuracy = met["accuracy"]
            existing.precision = met["precision"]
            existing.recall = met["recall"]
            existing.f1_score = met["f1_score"]
            existing.roc_auc = met["roc_auc"]
            existing.fpr = met["fpr"]
            existing.fnr = met["fnr"]
            existing.inference_ms = lat
        else:
            db.add(
                ModelMetric(
                    model_name=model_name,
                    accuracy=met["accuracy"],
                    precision=met["precision"],
                    recall=met["recall"],
                    f1_score=met["f1_score"],
                    roc_auc=met["roc_auc"],
                    fpr=met["fpr"],
                    fnr=met["fnr"],
                    inference_ms=lat,
                )
            )
    db.commit()


def purge_expired_records(db: Session) -> int:
    """Data minimization & retention enforcement: deletes telemetry older than retention_days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=config.retention_days)
    deleted_events = (
        db.query(BehaviourEvent).filter(BehaviourEvent.created_at < cutoff).delete()
    )
    db.commit()
    return int(deleted_events)


def create_visitor_session(
    db: Session,
    user: Optional[User] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    consent_acknowledged: bool = True,
) -> Tuple[VisitorSession, str]:
    sid = f"TG-{uuid.uuid4().hex[:12].upper()}"
    raw_token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(minutes=config.session_expire_minutes)

    sess = VisitorSession(
        session_id=sid,
        user_id=user.id if user else None,
        session_token_hash=hash_token(raw_token),
        status="ACTIVE",
        trust_score=85.0,
        risk_category="TRUSTED_HUMAN",
        human_probability=0.85,
        bot_probability=0.15,
        confidence_level=0.15,
        observation_count=0,
        request_count=0,
        ip_address=ip_address,
        user_agent=user_agent,
        consent_acknowledged=consent_acknowledged,
        expires_at=expires,
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)

    record_security_event(
        db,
        session_id=sid,
        event_type="SESSION_STARTED",
        severity="INFO",
        description="Behavioural monitoring session initialized with user disclosure.",
        action_taken="ALLOW",
    )
    return sess, raw_token


def store_behaviour_events(
    db: Session,
    session_id: str,
    events: List[BehaviourEventIn],
) -> int:
    """Persist only privacy-safe behavioural timing & coordinate payloads."""
    rows = []
    for ev in events:
        payload = {
            "x_position": ev.x_position,
            "y_position": ev.y_position,
            "scroll_delta_y": ev.scroll_delta_y,
            "scroll_speed": ev.scroll_speed,
            "key_hold_duration": ev.key_hold_duration,
            "key_interval": ev.key_interval,
            "element_type": ev.element_type,
            "interaction_duration": ev.interaction_duration,
        }
        # Drop None keys to keep storage compact
        compact = {k: v for k, v in payload.items() if v is not None}
        rows.append(
            BehaviourEvent(
                session_id=session_id,
                modality=ev.modality,
                event_type=ev.event_type,
                timestamp_ms=float(ev.timestamp),
                payload_json=json.dumps(compact),
            )
        )
    db.add_all(rows)
    db.commit()
    return len(rows)


def load_session_window_events(db: Session, session_id: str, limit: int = 400) -> List[Dict[str, Any]]:
    rows = (
        db.query(BehaviourEvent)
        .filter(BehaviourEvent.session_id == session_id)
        .order_by(BehaviourEvent.id.desc())
        .limit(limit)
        .all()
    )
    rows.reverse()
    out: List[Dict[str, Any]] = []
    for r in rows:
        data = json.loads(r.payload_json)
        data["modality"] = r.modality
        data["event_type"] = r.event_type
        data["timestamp"] = r.timestamp_ms
        out.append(data)
    return out


def run_session_inference(
    db: Session,
    sess: VisitorSession,
    override_events: Optional[List[Dict[str, Any]]] = None,
) -> PredictionResult:
    """Execute trained AI models on the session's sliding window and apply active defence."""
    events = override_events if override_events is not None else load_session_window_events(db, sess.session_id)
    prev_preds = (
        db.query(Prediction.trust_score)
        .filter(Prediction.session_id == sess.session_id)
        .order_by(Prediction.id.desc())
        .limit(5)
        .all()
    )
    prev_scores = [float(p[0]) for p in reversed(prev_preds)]
    next_obs = sess.observation_count + 1

    res = predictor.predict_session(
        events=events,
        request_count=sess.request_count,
        previous_trust_scores=prev_scores,
        observation_count=next_obs,
    )

    pred_row = Prediction(
        session_id=sess.session_id,
        human_probability=res.human_probability,
        bot_probability=res.bot_probability,
        suspicion_score=res.suspicion_score,
        trust_score=res.trust_score,
        confidence_level=res.confidence_level,
        risk_category=res.risk_category,
        security_action=res.security_action,
        detection_reason=res.detection_reason,
        mouse_prob=res.modality_probabilities.get("mouse"),
        keyboard_prob=res.modality_probabilities.get("keyboard"),
        browser_prob=res.modality_probabilities.get("browser"),
        anomaly_prob=res.modality_probabilities.get("session_anomaly"),
        inference_time_ms=res.inference_time_ms,
        feature_summary_json=json.dumps(res.feature_summaries),
    )
    db.add(pred_row)

    sess.observation_count = next_obs
    sess.trust_score = res.trust_score
    sess.risk_category = res.risk_category
    sess.human_probability = res.human_probability
    sess.bot_probability = res.bot_probability
    sess.confidence_level = res.confidence_level

    # Active Defence Escalation (respecting admin_override if explicitly granted)
    if not sess.admin_override:
        if res.security_action == "BLOCK":
            if sess.status != "BLOCKED":
                sess.status = "BLOCKED"
                record_security_event(
                    db,
                    session_id=sess.session_id,
                    event_type="SESSION_BLOCKED",
                    severity="CRITICAL",
                    description=f"Automated bot confirmed ({res.detection_reason}); trust={res.trust_score}",
                    action_taken="BLOCK",
                )
        elif res.security_action == "CHALLENGE":
            if sess.status == "ACTIVE":
                sess.status = "CHALLENGED"
                record_security_event(
                    db,
                    session_id=sess.session_id,
                    event_type="SESSION_CHALLENGED",
                    severity="MEDIUM",
                    description=f"Suspicious activity detected ({res.detection_reason}); additional verification requested.",
                    action_taken="CHALLENGE",
                )
        elif res.security_action == "ALLOW" and sess.status == "CHALLENGED":
            # Recover if genuine human behaviour is re-established
            sess.status = "ACTIVE"

    db.commit()
    db.refresh(sess)
    return res
