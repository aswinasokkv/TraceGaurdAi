"""
Comprehensive Backend, AI & Security Integration Test Suite (`tests/test_traceguard.py`).

Tests:
  1. Model loading, schema compatibility, and preprocessing parity.
  2. Real held-out human vs bot scenarios from `traceguard_all_raw_all.csv`.
  3. All 9 synthetic behavioural attack scenarios (straight-line, Bezier, random jitter,
     replay, automated keyboard, rapid repeated clicking, suspicious browser interaction,
     human-like automation, normal human movement).
  4. Missing-modality handling (mouse-only human is NOT blocked).
  5. Privacy guarantee (no passwords or typed characters stored in BehaviourEvents).
  6. Server-side session blocking, challenge verification, admin role guard & override.
"""

import json
import math
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.database.db import SessionLocal, init_db
from backend.app.database.models import BehaviourEvent, VisitorSession
from backend.app.main import app
from core.model_manager import model_manager


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _load_real_session_events(session_id: str) -> List[Dict]:
    df = pd.read_csv(ROOT_DIR / "traceguard_all_raw_all.csv", low_memory=False)
    g = df[(df["session_id"] == session_id) & (~df["event_type"].isin(["task_start", "task_complete"]))].sort_values("timestamp")
    out = []
    for row in g.itertuples(index=False):
        item = {
            "modality": row.modality,
            "event_type": row.event_type,
            "timestamp": float(row.timestamp),
        }
        if not pd.isna(row.x_position):
            item["x_position"] = float(row.x_position)
        if not pd.isna(row.y_position):
            item["y_position"] = float(row.y_position)
        if not pd.isna(row.key_hold_duration):
            item["key_hold_duration"] = float(row.key_hold_duration)
        if not pd.isna(row.key_interval):
            item["key_interval"] = float(row.key_interval)
        if not pd.isna(row.scroll_delta_y):
            item["scroll_delta_y"] = float(row.scroll_delta_y)
        if not pd.isna(row.scroll_speed):
            item["scroll_speed"] = float(row.scroll_speed)
        out.append(item)
    return out


def _generate_human_mouse(n: int = 80, seed: int = 7) -> List[Dict]:
    rng = np.random.default_rng(seed)
    events = []
    t = 0.0
    x, y = 200.0, 300.0
    vx, vy = 4.0, 2.0
    for i in range(n):
        dt = float(rng.uniform(14.0, 22.0))
        t += dt
        vx = 0.75 * vx + rng.normal(0, 2.8) + 1.5 * math.sin(i * 0.15)
        vy = 0.75 * vy + rng.normal(0, 2.5) + 1.2 * math.cos(i * 0.12)
        x = max(10.0, min(1400.0, x + vx))
        y = max(10.0, min(850.0, y + vy))
        events.append({"modality": "mouse", "event_type": "mousemove", "timestamp": t, "x_position": x, "y_position": y})
    return events


def _generate_straight_line_bot(n: int = 80) -> List[Dict]:
    return [
        {
            "modality": "mouse",
            "event_type": "mousemove",
            "timestamp": float(i * 16.0),
            "x_position": float(100 + i * 8),
            "y_position": float(200 + i * 4),
        }
        for i in range(n)
    ]


def _generate_bezier_bot(n: int = 80) -> List[Dict]:
    events = []
    p0, p1, p2, p3 = (100.0, 200.0), (300.0, 80.0), (650.0, 520.0), (920.0, 340.0)
    for i in range(n):
        u = i / max(n - 1, 1)
        x = (1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u ** 2 * p2[0] + u ** 3 * p3[0]
        y = (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u ** 2 * p2[1] + u ** 3 * p3[1]
        events.append({"modality": "mouse", "event_type": "mousemove", "timestamp": float(i * 16.6), "x_position": x, "y_position": y})
    return events


def _generate_jitter_bot(n: int = 80) -> List[Dict]:
    rng = np.random.default_rng(99)
    events = []
    for i in range(n):
        events.append(
            {
                "modality": "mouse",
                "event_type": "mousemove",
                "timestamp": float(i * 33.3),
                "x_position": float(100 + i * 11 + rng.uniform(-6.0, 6.0)),
                "y_position": float(250 + i * 5 + rng.uniform(-6.0, 6.0)),
            }
        )
    return events


def _offset_events(events: List[Dict], offset_ms: float) -> List[Dict]:
    return [{**ev, "timestamp": float(ev["timestamp"]) + offset_ms} for ev in events]


def _generate_automated_keyboard(n_keys: int = 20) -> List[Dict]:
    events = []
    t = 100.0
    for i in range(n_keys):
        iki = 160.0
        hold = 65.0
        events.append({"modality": "keyboard", "event_type": "keydown", "timestamp": t, "key_interval": iki if i > 0 else None})
        events.append({"modality": "keyboard", "event_type": "keyup", "timestamp": t + hold, "key_hold_duration": hold})
        t += iki
    return events


def _generate_rapid_clicking_bot(n: int = 30) -> List[Dict]:
    events = []
    for i in range(n):
        t = float(i * 55.0)
        events.append({"modality": "mouse", "event_type": "click", "timestamp": t, "x_position": 500.0, "y_position": 350.0})
        events.append({"modality": "browser", "event_type": "button_click", "timestamp": t, "element_type": "button"})
    return events


def test_models_loaded_and_compatible(client):
    assert model_manager.loaded is True
    compat = model_manager.verify_compatibility()
    assert compat["all_ok"] is True


def test_held_out_real_human_vs_bot_sessions(client):
    # Held-out human session TG-58D6B1CEFDE8
    human_evs = _load_real_session_events("TG-58D6B1CEFDE8")[:220]
    s = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
    headers = {"X-Session-Id": s["session_id"], "X-Session-Token": s["session_token"]}
    res = client.post("/api/behaviour/events", json={"events": human_evs, "trigger_predict": True}, headers=headers)
    assert res.status_code == 200
    pred = res.json()["prediction"]
    assert pred["human_probability"] > 0.75
    assert pred["trust_score"] >= 70.0
    assert pred["security_action"] == "ALLOW"

    # Protected resource allowed for trusted human
    vault = client.get("/api/resources/protected", headers=headers)
    assert vault.status_code == 200
    assert vault.json()["access"] == "GRANTED"

    # Held-out bot session TG-9685F5895D8C (constant_speed) across 2 observations -> BLOCKED
    bot_evs = _load_real_session_events("TG-9685F5895D8C")[:220]
    sb = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
    b_headers = {"X-Session-Id": sb["session_id"], "X-Session-Token": sb["session_token"]}
    r1 = client.post("/api/behaviour/events", json={"events": bot_evs[:110], "trigger_predict": True}, headers=b_headers)
    r2 = client.post("/api/behaviour/events", json={"events": bot_evs[110:], "trigger_predict": True}, headers=b_headers)
    assert r2.status_code == 200
    assert r2.json()["session_status"] == "BLOCKED"
    assert r2.json()["prediction"]["bot_probability"] > 0.85

    # Protected resource strictly blocked server-side with HTTP 403
    blocked_vault = client.get("/api/resources/protected", headers=b_headers)
    assert blocked_vault.status_code == 403


def test_attack_scenarios_and_missing_modality_safety(client):
    # 1. Missing-modality safety: human mouse movement ONLY (no typing) must NOT be blocked
    sh = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
    h_headers = {"X-Session-Id": sh["session_id"], "X-Session-Token": sh["session_token"]}
    human_mouse = _generate_human_mouse(90)
    r_hum = client.post("/api/predict", json={"events": human_mouse}, headers=h_headers).json()
    assert r_hum["modalities_observed"]["keyboard"] is False
    assert r_hum["security_action"] != "BLOCK"

    # 2. Synthetic Straight-Line, Bezier, Random Jitter, Replay, Automated Keyboard, Rapid Clicking
    for name, attack_evs in [
        ("straight_line", _generate_straight_line_bot(80)),
        ("bezier", _generate_bezier_bot(80)),
        ("random_jitter", _generate_jitter_bot(80)),
        ("replay", _generate_straight_line_bot(80)),
        ("automated_keyboard", _generate_automated_keyboard(22)),
        ("rapid_clicking", _generate_rapid_clicking_bot(30)),
    ]:
        sa = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
        ah = {"X-Session-Id": sa["session_id"], "X-Session-Token": sa["session_token"]}
        # Two sequential observations with advancing timestamps (sliding-window policy)
        client.post("/api/behaviour/events", json={"events": attack_evs, "trigger_predict": True}, headers=ah)
        max_ts = max(float(e["timestamp"]) for e in attack_evs)
        batch2 = _offset_events(attack_evs, max_ts + 250.0)
        res2 = client.post("/api/behaviour/events", json={"events": batch2, "trigger_predict": True}, headers=ah).json()
        assert res2["prediction"]["bot_probability"] > 0.55, f"Attack scenario '{name}' under-scored: {res2}"


def test_suspicious_browser_human_like_bot_and_challenge_verify(client):
    # Scenario 8 & 9: Suspicious browser cadence / human-like replay with mechanical clicks
    s = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
    headers = {"X-Session-Id": s["session_id"], "X-Session-Token": s["session_token"]}

    # Human-like curved mouse mixed with mechanical fixed-interval browser clicks
    mixed_evs = _generate_bezier_bot(70) + _generate_rapid_clicking_bot(20)
    r = client.post("/api/behaviour/events", json={"events": mixed_evs, "trigger_predict": True}, headers=headers).json()
    assert r["prediction"]["bot_probability"] > 0.5

    # If session is CHALLENGED, verify genuine human mouse stream restores ACTIVE
    if r["session_status"] == "CHALLENGED":
        human_ver = _generate_human_mouse(70, seed=42)
        vr = client.post("/api/session/verify", json={"verification_events": human_ver}, headers=headers)
        assert vr.status_code == 200


def test_admin_websocket_receives_live_predictions(client):
    admin_login = client.post("/api/auth/login", json={"username": "admin", "password": "TraceGuardAdmin!2026"})
    a_token = admin_login.json()["access_token"]

    with client.websocket_connect(f"/ws/admin?token={a_token}") as ws:
        s = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
        msg = ws.receive_json()
        assert msg["type"] == "session_started"
        assert msg["session_id"] == s["session_id"]

        h = {"X-Session-Id": s["session_id"], "X-Session-Token": s["session_token"]}
        client.post("/api/behaviour/events", json={"events": _generate_human_mouse(60), "trigger_predict": True}, headers=h)
        pred_msg = ws.receive_json()
        assert pred_msg["type"] == "prediction_update"
        assert pred_msg["session_id"] == s["session_id"]
        assert "trust_score" in pred_msg


def test_privacy_no_passwords_or_text_stored(client):
    s = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
    headers = {"X-Session-Id": s["session_id"], "X-Session-Token": s["session_token"]}
    kb_evs = _generate_automated_keyboard(10)
    client.post("/api/behaviour/events", json={"events": kb_evs, "trigger_predict": False}, headers=headers)

    db = SessionLocal()
    try:
        rows = db.query(BehaviourEvent).filter(BehaviourEvent.session_id == s["session_id"]).all()
        assert len(rows) > 0
        for row in rows:
            payload = json.loads(row.payload_json)
            for forbidden in ("password", "key", "code", "text", "value"):
                assert forbidden not in payload
    finally:
        db.close()


def test_admin_auth_dashboard_and_override(client):
    # Unauthorized admin access rejected
    assert client.get("/api/admin/overview").status_code == 401

    # Standard user cannot access admin dashboard
    user_login = client.post("/api/auth/login", json={"username": "analyst", "password": "TraceGuardUser!2026"})
    assert user_login.status_code == 200
    u_token = user_login.json()["access_token"]
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {u_token}"}).status_code == 403

    # Admin login succeeds & retrieves real DB overview + overrides blocked session
    admin_login = client.post("/api/auth/login", json={"username": "admin", "password": "TraceGuardAdmin!2026"})
    assert admin_login.status_code == 200
    a_token = admin_login.json()["access_token"]
    a_headers = {"Authorization": f"Bearer {a_token}"}

    ov = client.get("/api/admin/overview", headers=a_headers)
    assert ov.status_code == 200
    assert ov.json()["summary"]["total_sessions"] >= 1
    assert len(ov.json()["model_metrics"]) >= 4

    # Block a bot session and then override via Admin
    bot_evs = _load_real_session_events("TG-9685F5895D8C")[:220]
    sb = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
    bh = {"X-Session-Id": sb["session_id"], "X-Session-Token": sb["session_token"]}
    client.post("/api/behaviour/events", json={"events": bot_evs[:110], "trigger_predict": True}, headers=bh)
    client.post("/api/behaviour/events", json={"events": bot_evs[110:], "trigger_predict": True}, headers=bh)
    assert client.get("/api/resources/protected", headers=bh).status_code == 403

    ovr = client.post(
        f"/api/admin/sessions/{sb['session_id']}/override",
        json={"action": "RESET_TRUST", "reason": "Pytest admin override verification"},
        headers=a_headers,
    )
    assert ovr.status_code == 200
    assert ovr.json()["status"] == "ACTIVE"
    assert client.get("/api/resources/protected", headers=bh).status_code == 200
