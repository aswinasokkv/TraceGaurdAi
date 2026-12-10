"""
FastAPI REST & WebSocket Routes (`backend/app/api/routes.py`).

Implements:
  - Session lifecycle & telemetry:
      POST /api/session/start
      POST /api/behaviour/events
      POST /api/predict
      GET  /api/session/status
      POST /api/session/verify
      POST /api/session/end
  - Authentication & Protected Website Resources:
      POST /api/auth/register
      POST /api/auth/login
      GET  /api/auth/me
      GET  /api/resources/protected
  - Admin Security Dashboard & Live WebSocket:
      GET  /api/admin/overview
      GET  /api/admin/sessions
      GET  /api/admin/sessions/{session_id}
      GET  /api/admin/alerts
      POST /api/admin/sessions/{session_id}/override
      WS   /ws/admin
"""

import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.database.models import (
    BehaviourEvent,
    ModelMetric,
    Prediction,
    SecurityEvent,
    User,
    VisitorSession,
)
from backend.app.models.schemas import (
    AdminOverrideRequest,
    BehaviourBatchRequest,
    LoginRequest,
    PredictRequest,
    RegisterRequest,
    SessionStartRequest,
    VerifySessionRequest,
)
from backend.app.security.auth import (
    create_access_token,
    decode_token,
    get_current_user,
    get_current_user_optional,
    hash_password,
    require_admin,
    verify_password,
)
from backend.app.security.defence import (
    enforce_rate_limit,
    record_security_event,
    require_unblocked_session,
    validate_session_token,
)
from backend.app.services.session_service import (
    create_visitor_session,
    run_session_inference,
    store_behaviour_events,
)
from backend.app.services.ws_manager import ws_hub
from core.model_manager import model_manager


router = APIRouter()


@router.get("/api/health")
def health_check(request: Request):
    startup_error = getattr(request.app.state, "startup_error", None)
    return {
        "status": "degraded" if (startup_error or model_manager.errors) else "ok",
        "models_loaded": model_manager.loaded,
        "model_errors": model_manager.errors or None,
        "startup_error": startup_error,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ---------------- Authentication Endpoints ----------------

@router.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(req: RegisterRequest, db: Session = Depends(get_db)):
    exists = (
        db.query(User)
        .filter((User.username == req.username) | (User.email == req.email))
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    user = User(
        username=req.username.strip(),
        email=req.email.strip().lower(),
        hashed_password=hash_password(req.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": user.username, "role": user.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role},
    }


@router.post("/api/auth/login")
def login_user(req: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter((User.username == req.username) | (User.email == req.username))
        .first()
    )
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.username, "role": user.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role},
    }


@router.get("/api/auth/me")
def get_me(user: User = Depends(get_current_user)):
    return {"id": user.id, "username": user.username, "email": user.email, "role": user.role}


# ---------------- Behavioural Session Endpoints ----------------

@router.post("/api/session/start")
async def start_session(
    req: SessionStartRequest,
    request: Request,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request)
    ip = request.client.host if request.client else "unknown"
    ua = req.user_agent or request.headers.get("user-agent", "")[:250]
    sess, raw_token = create_visitor_session(
        db=db,
        user=user,
        ip_address=ip,
        user_agent=ua,
        consent_acknowledged=req.consent_acknowledged,
    )
    await ws_hub.broadcast_admin(
        {
            "type": "session_started",
            "session_id": sess.session_id,
            "status": sess.status,
            "trust_score": sess.trust_score,
            "risk_category": sess.risk_category,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    return {
        "session_id": sess.session_id,
        "session_token": raw_token,
        "status": sess.status,
        "trust_score": sess.trust_score,
        "risk_category": sess.risk_category,
        "disclosure": "TRACEGUARD collects interaction timing and cursor coordinates only. Typed characters and passwords are never captured.",
    }


@router.post("/api/behaviour/events")
async def ingest_behaviour_events(
    req: BehaviourBatchRequest,
    request: Request,
    sess: VisitorSession = Depends(validate_session_token),
    db: Session = Depends(get_db),
):
    req_hits = enforce_rate_limit(request, sess.session_id)
    if sess.status == "BLOCKED" and not sess.admin_override:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "ACCESS_RESTRICTED", "session_id": sess.session_id, "status": sess.status},
        )

    stored = store_behaviour_events(db, sess.session_id, req.events)
    sess.request_count += 1
    db.commit()

    prediction_payload = None
    if req.trigger_predict:
        res = run_session_inference(db, sess)
        prediction_payload = res.to_dict()
        await ws_hub.broadcast_admin(
            {
                "type": "prediction_update",
                "session_id": sess.session_id,
                "status": sess.status,
                "rate_hits_1m": req_hits,
                **prediction_payload,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    return {
        "stored_events": stored,
        "session_id": sess.session_id,
        "session_status": sess.status,
        "prediction": prediction_payload,
    }


@router.post("/api/predict")
async def predict_endpoint(
    req: PredictRequest,
    request: Request,
    sess: VisitorSession = Depends(validate_session_token),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, sess.session_id)
    if req.events:
        store_behaviour_events(db, sess.session_id, req.events)
    res = run_session_inference(db, sess)
    await ws_hub.broadcast_admin(
        {
            "type": "prediction_update",
            "session_id": sess.session_id,
            "status": sess.status,
            **res.to_dict(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    return {
        "session_id": sess.session_id,
        "session_status": sess.status,
        **res.to_dict(),
    }


@router.get("/api/session/status")
def get_session_status(
    sess: VisitorSession = Depends(validate_session_token),
    db: Session = Depends(get_db),
):
    latest_pred = (
        db.query(Prediction)
        .filter(Prediction.session_id == sess.session_id)
        .order_by(Prediction.id.desc())
        .first()
    )
    return {
        "session_id": sess.session_id,
        "status": sess.status,
        "trust_score": sess.trust_score,
        "risk_category": sess.risk_category,
        "human_probability": sess.human_probability,
        "bot_probability": sess.bot_probability,
        "confidence_level": sess.confidence_level,
        "observation_count": sess.observation_count,
        "admin_override": sess.admin_override,
        "latest_reason": latest_pred.detection_reason if latest_pred else "Monitoring active",
        "latest_inference_ms": latest_pred.inference_time_ms if latest_pred else 0.0,
    }


@router.post("/api/session/verify")
async def verify_suspicious_session(
    req: VerifySessionRequest,
    request: Request,
    sess: VisitorSession = Depends(validate_session_token),
    db: Session = Depends(get_db),
):
    """
    Evaluate genuine natural-movement verification telemetry for a CHALLENGED session.
    Does not grant an unverified bypass; runs full AI model inference on the verification stream.
    """
    enforce_rate_limit(request, sess.session_id)
    if sess.status == "BLOCKED" and not sess.admin_override:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Blocked sessions require administrator override.",
        )

    store_behaviour_events(db, sess.session_id, req.verification_events)
    ver_dicts = [
        {
            "modality": ev.modality,
            "event_type": ev.event_type,
            "timestamp": ev.timestamp,
            "x_position": ev.x_position,
            "y_position": ev.y_position,
            "key_hold_duration": ev.key_hold_duration,
            "key_interval": ev.key_interval,
            "scroll_delta_y": ev.scroll_delta_y,
            "scroll_speed": ev.scroll_speed,
        }
        for ev in req.verification_events
    ]
    res = run_session_inference(db, sess, override_events=ver_dicts)

    verified = res.trust_score >= 60.0 and res.bot_probability < 0.45
    if verified:
        sess.status = "ACTIVE"
        sess.trust_score = max(res.trust_score, 78.0)
        sess.risk_category = "TRUSTED_HUMAN"
        db.commit()
        record_security_event(
            db,
            session_id=sess.session_id,
            event_type="VERIFICATION_PASSED",
            severity="INFO",
            description=f"Behavioural verification passed (bot_prob={res.bot_probability:.3f}).",
            action_taken="ALLOW",
        )
    else:
        sess.status = "BLOCKED"
        sess.risk_category = "HIGH_RISK"
        db.commit()
        record_security_event(
            db,
            session_id=sess.session_id,
            event_type="VERIFICATION_FAILED",
            severity="HIGH",
            description=f"Verification failed AI check ({res.detection_reason}).",
            action_taken="BLOCK",
        )

    await ws_hub.broadcast_admin(
        {
            "type": "verification_result",
            "session_id": sess.session_id,
            "verified": verified,
            "status": sess.status,
            "trust_score": sess.trust_score,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    return {
        "verified": verified,
        "session_status": sess.status,
        "trust_score": sess.trust_score,
        "prediction": res.to_dict(),
    }


@router.post("/api/session/end")
def end_session(
    sess: VisitorSession = Depends(validate_session_token),
    db: Session = Depends(get_db),
):
    if sess.status != "BLOCKED":
        sess.status = "ENDED"
        db.commit()
    return {"session_id": sess.session_id, "status": sess.status}


# ---------------- Protected Enterprise Website Resources ----------------

@router.get("/api/resources/protected")
def get_protected_resources(
    sess: VisitorSession = Depends(require_unblocked_session),
    user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Protected web resource gated by server-side TRACEGUARD active defence.
    Blocked or challenged sessions are stopped here before receiving data.
    """
    return {
        "access": "GRANTED",
        "session_id": sess.session_id,
        "trust_score": sess.trust_score,
        "risk_category": sess.risk_category,
        "authenticated_user": user.username if user else "Guest (Verified Human Session)",
        "resources": [
            {
                "id": "RES-101",
                "title": "Q4 Threat Intelligence Brief",
                "classification": "CONFIDENTIAL",
                "summary": "Behavioral telemetry baseline across enterprise login gateways.",
            },
            {
                "id": "RES-102",
                "title": "Zero-Friction Bot Mitigation Policy",
                "classification": "INTERNAL",
                "summary": "Adaptive trust-score thresholds calibrated with out-of-fold validation.",
            },
            {
                "id": "RES-103",
                "title": "API Gateway Rate-Limit & Session Token Rules",
                "classification": "RESTRICTED",
                "summary": "Server-side revocation policies for confirmed scripted automation.",
            },
        ],
    }


# ---------------- Admin Security Dashboard Endpoints ----------------

@router.get("/api/admin/overview")
def admin_overview(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_sessions = db.query(VisitorSession).count()
    human_sessions = (
        db.query(VisitorSession)
        .filter(VisitorSession.risk_category == "TRUSTED_HUMAN")
        .count()
    )
    suspicious_sessions = (
        db.query(VisitorSession)
        .filter(VisitorSession.risk_category == "SUSPICIOUS_ACTIVITY")
        .count()
    )
    bot_sessions = (
        db.query(VisitorSession)
        .filter(
            (VisitorSession.risk_category == "HIGH_RISK")
            | (VisitorSession.status == "BLOCKED")
        )
        .count()
    )

    avg_latency = db.query(func.avg(Prediction.inference_time_ms)).scalar() or 0.0
    avg_trust = db.query(func.avg(VisitorSession.trust_score)).scalar() or 0.0

    latest_session = (
        db.query(VisitorSession).order_by(VisitorSession.updated_at.desc()).first()
    )

    # Modality-level average bot probabilities from real Prediction rows
    avg_mouse = db.query(func.avg(Prediction.mouse_prob)).scalar()
    avg_kb = db.query(func.avg(Prediction.keyboard_prob)).scalar()
    avg_br = db.query(func.avg(Prediction.browser_prob)).scalar()

    recent_preds = (
        db.query(Prediction).order_by(Prediction.id.desc()).limit(20).all()
    )
    recent_alerts = (
        db.query(SecurityEvent).order_by(SecurityEvent.id.desc()).limit(20).all()
    )
    model_metrics = db.query(ModelMetric).all()

    return {
        "summary": {
            "total_sessions": total_sessions,
            "human_sessions": human_sessions,
            "suspicious_sessions": suspicious_sessions,
            "bot_sessions": bot_sessions,
            "live_trust_score": round(latest_session.trust_score, 2) if latest_session else 0.0,
            "average_trust_score": round(float(avg_trust), 2),
            "average_inference_ms": round(float(avg_latency), 3),
        },
        "modality_averages": {
            "mouse_bot_prob": round(float(avg_mouse), 4) if avg_mouse is not None else None,
            "keyboard_bot_prob": round(float(avg_kb), 4) if avg_kb is not None else None,
            "browser_bot_prob": round(float(avg_br), 4) if avg_br is not None else None,
        },
        "recent_predictions": [
            {
                "id": p.id,
                "session_id": p.session_id,
                "trust_score": p.trust_score,
                "bot_probability": p.bot_probability,
                "human_probability": p.human_probability,
                "confidence_level": p.confidence_level,
                "risk_category": p.risk_category,
                "security_action": p.security_action,
                "detection_reason": p.detection_reason,
                "inference_time_ms": p.inference_time_ms,
                "created_at": p.created_at.isoformat(),
            }
            for p in recent_preds
        ],
        "recent_alerts": [
            {
                "id": a.id,
                "session_id": a.session_id,
                "event_type": a.event_type,
                "severity": a.severity,
                "description": a.description,
                "action_taken": a.action_taken,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_alerts
        ],
        "model_metrics": [
            {
                "model_name": m.model_name,
                "accuracy": m.accuracy,
                "precision": m.precision,
                "recall": m.recall,
                "f1_score": m.f1_score,
                "roc_auc": m.roc_auc,
                "fpr": m.fpr,
                "fnr": m.fnr,
                "inference_ms": m.inference_ms,
            }
            for m in model_metrics
        ],
    }


@router.get("/api/admin/sessions")
def admin_list_sessions(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(VisitorSession).order_by(VisitorSession.updated_at.desc()).limit(100).all()
    return [
        {
            "session_id": s.session_id,
            "status": s.status,
            "trust_score": s.trust_score,
            "risk_category": s.risk_category,
            "human_probability": s.human_probability,
            "bot_probability": s.bot_probability,
            "confidence_level": s.confidence_level,
            "observation_count": s.observation_count,
            "request_count": s.request_count,
            "admin_override": s.admin_override,
            "ip_address": s.ip_address,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in rows
    ]


@router.get("/api/admin/sessions/{session_id}")
def admin_session_detail(
    session_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    s = db.query(VisitorSession).filter(VisitorSession.session_id == session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")

    preds = (
        db.query(Prediction)
        .filter(Prediction.session_id == session_id)
        .order_by(Prediction.id.asc())
        .all()
    )
    alerts = (
        db.query(SecurityEvent)
        .filter(SecurityEvent.session_id == session_id)
        .order_by(SecurityEvent.id.desc())
        .all()
    )
    event_counts = dict(
        db.query(BehaviourEvent.modality, func.count(BehaviourEvent.id))
        .filter(BehaviourEvent.session_id == session_id)
        .group_by(BehaviourEvent.modality)
        .all()
    )

    latest_features = {}
    if preds and preds[-1].feature_summary_json:
        latest_features = json.loads(preds[-1].feature_summary_json)

    return {
        "session": {
            "session_id": s.session_id,
            "status": s.status,
            "trust_score": s.trust_score,
            "risk_category": s.risk_category,
            "human_probability": s.human_probability,
            "bot_probability": s.bot_probability,
            "confidence_level": s.confidence_level,
            "observation_count": s.observation_count,
            "request_count": s.request_count,
            "admin_override": s.admin_override,
            "override_reason": s.override_reason,
            "ip_address": s.ip_address,
            "user_agent": s.user_agent,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        },
        "event_counts": event_counts,
        "latest_features": latest_features,
        "predictions": [
            {
                "id": p.id,
                "trust_score": p.trust_score,
                "bot_probability": p.bot_probability,
                "human_probability": p.human_probability,
                "confidence_level": p.confidence_level,
                "risk_category": p.risk_category,
                "security_action": p.security_action,
                "detection_reason": p.detection_reason,
                "mouse_prob": p.mouse_prob,
                "keyboard_prob": p.keyboard_prob,
                "browser_prob": p.browser_prob,
                "anomaly_prob": p.anomaly_prob,
                "inference_time_ms": p.inference_time_ms,
                "created_at": p.created_at.isoformat(),
            }
            for p in preds
        ],
        "security_events": [
            {
                "id": a.id,
                "event_type": a.event_type,
                "severity": a.severity,
                "description": a.description,
                "action_taken": a.action_taken,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts
        ],
    }


@router.post("/api/admin/sessions/{session_id}/override")
async def admin_override_session(
    session_id: str,
    req: AdminOverrideRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    s = db.query(VisitorSession).filter(VisitorSession.session_id == session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")

    if req.action in {"UNBLOCK", "RESET_TRUST"}:
        s.status = "ACTIVE"
        s.admin_override = True
        s.override_reason = req.reason
        if req.action == "RESET_TRUST":
            s.trust_score = 85.0
            s.risk_category = "TRUSTED_HUMAN"
        action_taken = "ALLOW"
    else:
        s.status = "BLOCKED"
        s.admin_override = False
        s.override_reason = req.reason
        s.risk_category = "HIGH_RISK"
        action_taken = "BLOCK"

    db.commit()
    record_security_event(
        db,
        session_id=session_id,
        event_type="ADMIN_OVERRIDE",
        severity="INFO",
        description=f"Admin '{admin.username}' applied {req.action}: {req.reason}",
        action_taken=action_taken,
    )
    await ws_hub.broadcast_admin(
        {
            "type": "admin_override",
            "session_id": session_id,
            "status": s.status,
            "trust_score": s.trust_score,
            "action": req.action,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    return {"session_id": session_id, "status": s.status, "admin_override": s.admin_override}


@router.websocket("/ws/admin")
async def admin_websocket(websocket: WebSocket, token: Optional[str] = Query(default=None)):
    """Authenticated WebSocket channel pushing live predictions and alerts to the Admin Dashboard."""
    if not token:
        await websocket.close(code=1008)
        return
    try:
        payload = decode_token(token)
        if payload.get("role") != "admin":
            await websocket.close(code=1008)
            return
    except Exception:
        await websocket.close(code=1008)
        return

    await ws_hub.connect_admin(websocket)
    try:
        while True:
            # Keep connection alive; ignore client pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_hub.disconnect_admin(websocket)
