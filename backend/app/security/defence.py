"""
Active Defence, Rate Limiting & Session Guard (`backend/app/security/defence.py`).

Enforces server-side session blocking, token validation, request rate limiting,
repeated-request anomaly tracking, and administrator overrides.
"""

import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Deque, Dict, Optional

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.database.models import SecurityEvent, VisitorSession
from backend.app.security.auth import hash_token


class SlidingRateLimiter:
    """In-memory per-IP / per-session sliding-window rate limiter & burst detector."""

    def __init__(self, max_requests: int = 180, window_seconds: float = 60.0):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> tuple[bool, int]:
        now = time.time()
        q = self._hits[key]
        cutoff = now - self.window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        q.append(now)
        return len(q) <= self.max_requests, len(q)


rate_limiter = SlidingRateLimiter(max_requests=240, window_seconds=60.0)


def enforce_rate_limit(request: Request, session_id: Optional[str] = None) -> int:
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{session_id or 'anon'}"
    allowed, count = rate_limiter.check(key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Automated request flooding detected.",
        )
    return count


def validate_session_token(
    x_session_id: Optional[str] = Header(default=None),
    x_session_token: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> VisitorSession:
    if not x_session_id or not x_session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active TRACEGUARD session headers (X-Session-Id, X-Session-Token) required.",
        )
    sess = db.query(VisitorSession).filter(VisitorSession.session_id == x_session_id).first()
    if sess is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if sess.session_token_hash != hash_token(x_session_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked session token")

    exp = sess.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        sess.status = "ENDED"
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")

    if sess.status == "ENDED":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has ended")

    return sess


def require_unblocked_session(
    sess: VisitorSession = Depends(validate_session_token),
    db: Session = Depends(get_db),
) -> VisitorSession:
    """Server-side guard preventing blocked bot sessions from accessing protected resources."""
    if sess.status == "BLOCKED" and not sess.admin_override:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "ACCESS_RESTRICTED",
                "message": "Session restricted by TRACEGUARD AI due to automated behaviour.",
                "session_id": sess.session_id,
                "trust_score": sess.trust_score,
                "risk_category": sess.risk_category,
            },
        )
    if sess.status == "CHALLENGED" and not sess.admin_override:
        raise HTTPException(
            status_code=status.HTTP_428_PRECONDITION_REQUIRED,
            detail={
                "error": "VERIFICATION_REQUIRED",
                "message": "Additional behavioural verification required before accessing protected resources.",
                "session_id": sess.session_id,
                "trust_score": sess.trust_score,
                "risk_category": sess.risk_category,
            },
        )
    sess.request_count += 1
    db.commit()
    return sess


def record_security_event(
    db: Session,
    session_id: str,
    event_type: str,
    severity: str,
    description: str,
    action_taken: str,
) -> SecurityEvent:
    ev = SecurityEvent(
        session_id=session_id,
        event_type=event_type,
        severity=severity,
        description=description,
        action_taken=action_taken,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev
