#!/usr/bin/env python3
"""
TRACEGUARD Human vs Bot Visitor Simulator (`scripts/simulate_visitors.py`).

Simulates realistic organic human visitors and automated bot archetypes
against the live TRACEGUARD website (Playwright real browser) or backend API,
printing trust scores, AI probabilities, and server-side access decisions.

All simulated sessions are scored by the real trained backend AI models and
persisted to the database so they appear live in the Admin Security Console.
"""

import argparse
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import httpx
import numpy as np
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


BOT_PROFILES = [
    "straight_line",
    "bezier",
    "random_jitter",
    "automated_keyboard",
    "rapid_click",
    "replay",
]


def generate_human_stream(seed: int = 101, offset_ms: float = 0.0) -> List[Dict[str, Any]]:
    """Generate organic human-like mouse, timing-only keyboard, and browser events."""
    rng = np.random.default_rng(seed)
    events: List[Dict[str, Any]] = []
    t = offset_ms
    x, y = 260.0, 240.0
    vx, vy = 3.5, 1.8

    # Natural curved exploration with acceleration/deceleration & micro-pauses
    for i in range(95):
        dt = float(rng.uniform(14.0, 24.0))
        if i in (28, 63):
            dt += float(rng.uniform(180.0, 420.0))  # human reading/thinking pause
        t += dt
        vx = 0.72 * vx + float(rng.normal(0.0, 2.9)) + 1.8 * math.sin(i * 0.14)
        vy = 0.72 * vy + float(rng.normal(0.0, 2.6)) + 1.4 * math.cos(i * 0.11)
        x = max(20.0, min(1240.0, x + vx))
        y = max(20.0, min(760.0, y + vy))
        events.append(
            {
                "modality": "mouse",
                "event_type": "mousemove",
                "timestamp": round(t, 1),
                "x_position": round(x, 1),
                "y_position": round(y, 1),
            }
        )

    # Human typing timing (variable hold & variable IKI with natural pauses)
    for k in range(18):
        iki = float(rng.uniform(140.0, 440.0))
        if k in (6, 12):
            iki += float(rng.uniform(450.0, 800.0))
        hold = float(rng.uniform(65.0, 175.0))
        t += iki
        events.append(
            {
                "modality": "keyboard",
                "event_type": "keydown",
                "timestamp": round(t, 1),
                "key_interval": round(iki, 1) if k > 0 else None,
            }
        )
        events.append(
            {
                "modality": "keyboard",
                "event_type": "keyup",
                "timestamp": round(t + hold, 1),
                "key_hold_duration": round(hold, 1),
            }
        )
        t += hold

    # Natural clicks & scroll
    for c in range(4):
        t += float(rng.uniform(550.0, 1600.0))
        events.append(
            {
                "modality": "browser",
                "event_type": "button_click",
                "timestamp": round(t, 1),
                "element_type": "button",
            }
        )
        t += float(rng.uniform(250.0, 900.0))
        events.append(
            {
                "modality": "browser",
                "event_type": "scroll",
                "timestamp": round(t, 1),
                "scroll_delta_y": float(rng.integers(80, 260)),
                "scroll_speed": float(rng.uniform(110.0, 340.0)),
            }
        )

    return events


def generate_bot_stream(profile: str, offset_ms: float = 0.0) -> List[Dict[str, Any]]:
    """Generate automated bot telemetry streams across distinct bot archetypes."""
    events: List[Dict[str, Any]] = []
    t = offset_ms

    if profile == "straight_line":
        for i in range(85):
            t += 16.5
            events.append(
                {
                    "modality": "mouse",
                    "event_type": "mousemove",
                    "timestamp": round(t, 1),
                    "x_position": round(100.0 + i * 9.5, 1),
                    "y_position": round(180.0 + i * 4.5, 1),
                }
            )
    elif profile == "bezier":
        p0, p1, p2, p3 = (110.0, 200.0), (320.0, 70.0), (680.0, 560.0), (960.0, 330.0)
        for i in range(85):
            u = i / 84.0
            x = (1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u ** 2 * p2[0] + u ** 3 * p3[0]
            y = (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u ** 2 * p2[1] + u ** 3 * p3[1]
            t += 16.6
            events.append(
                {
                    "modality": "mouse",
                    "event_type": "mousemove",
                    "timestamp": round(t, 1),
                    "x_position": round(x, 1),
                    "y_position": round(y, 1),
                }
            )
    elif profile == "random_jitter":
        rng = np.random.default_rng(77)
        for i in range(85):
            t += 33.3
            events.append(
                {
                    "modality": "mouse",
                    "event_type": "mousemove",
                    "timestamp": round(t, 1),
                    "x_position": round(120.0 + i * 11.0 + float(rng.uniform(-6.0, 6.0)), 1),
                    "y_position": round(240.0 + i * 5.0 + float(rng.uniform(-6.0, 6.0)), 1),
                }
            )
    elif profile == "replay":
        for i in range(85):
            t += 16.0
            events.append(
                {
                    "modality": "mouse",
                    "event_type": "mousemove",
                    "timestamp": round(t, 1),
                    "x_position": round(150.0 + i * 8.0, 1),
                    "y_position": round(220.0 + i * 4.0, 1),
                }
            )
    elif profile == "automated_keyboard":
        # Mechanical typing + straight movement
        for i in range(55):
            t += 16.5
            events.append(
                {
                    "modality": "mouse",
                    "event_type": "mousemove",
                    "timestamp": round(t, 1),
                    "x_position": round(200.0 + i * 7.0, 1),
                    "y_position": round(300.0 + i * 3.0, 1),
                }
            )
        for k in range(22):
            iki = 160.0
            hold = 65.0
            t += iki
            events.append(
                {
                    "modality": "keyboard",
                    "event_type": "keydown",
                    "timestamp": round(t, 1),
                    "key_interval": iki if k > 0 else None,
                }
            )
            events.append(
                {
                    "modality": "keyboard",
                    "event_type": "keyup",
                    "timestamp": round(t + hold, 1),
                    "key_hold_duration": hold,
                }
            )
            t += hold
    elif profile == "rapid_click":
        for i in range(30):
            t += 55.0
            events.append(
                {
                    "modality": "mouse",
                    "event_type": "click",
                    "timestamp": round(t, 1),
                    "x_position": 520.0,
                    "y_position": 360.0,
                }
            )
            events.append(
                {
                    "modality": "browser",
                    "event_type": "button_click",
                    "timestamp": round(t, 1),
                    "element_type": "button",
                }
            )

    # Add mechanical keyboard/click cadence for mouse bots so multimodal signal is complete
    if profile in {"straight_line", "bezier", "random_jitter", "replay"}:
        for k in range(14):
            iki = 165.0
            hold = 66.0
            t += iki
            events.append(
                {
                    "modality": "keyboard",
                    "event_type": "keydown",
                    "timestamp": round(t, 1),
                    "key_interval": iki if k > 0 else None,
                }
            )
            events.append(
                {
                    "modality": "keyboard",
                    "event_type": "keyup",
                    "timestamp": round(t + hold, 1),
                    "key_hold_duration": hold,
                }
            )
            t += hold

    return events


def simulate_via_api(profile: str, backend_url: str) -> Dict[str, Any]:
    """Simulate a 2-window visitor session directly against the FastAPI backend."""
    with httpx.Client(base_url=backend_url, timeout=15.0) as client:
        start_res = client.post("/api/session/start", json={"consent_acknowledged": True}).json()
        sid = start_res["session_id"]
        headers = {"X-Session-Id": sid, "X-Session-Token": start_res["session_token"]}

        if profile == "human":
            batch1 = generate_human_stream(seed=int(time.time() * 10) % 10000, offset_ms=0.0)
            max_t = max(e["timestamp"] for e in batch1)
            batch2 = generate_human_stream(seed=(int(time.time() * 10) + 17) % 10000, offset_ms=max_t + 300.0)
        else:
            batch1 = generate_bot_stream(profile, offset_ms=0.0)
            max_t = max(e["timestamp"] for e in batch1)
            batch2 = generate_bot_stream(profile, offset_ms=max_t + 250.0)

        client.post("/api/behaviour/events", json={"events": batch1, "trigger_predict": True}, headers=headers)
        r2 = client.post("/api/behaviour/events", json={"events": batch2, "trigger_predict": True}, headers=headers).json()
        vault_resp = client.get("/api/resources/protected", headers=headers)

        pred = r2.get("prediction") or {}
        return {
            "profile": profile.upper(),
            "session_id": sid,
            "session_status": r2["session_status"],
            "trust_score": pred.get("trust_score", 0.0),
            "human_prob": pred.get("human_probability", 0.0),
            "bot_prob": pred.get("bot_probability", 0.0),
            "confidence": pred.get("confidence_level", 0.0),
            "action": pred.get("security_action", "UNKNOWN"),
            "vault_http": vault_resp.status_code,
            "latency_ms": pred.get("inference_time_ms", 0.0),
            "reason": pred.get("detection_reason", ""),
        }


def simulate_via_browser(profile: str, frontend_url: str, headed: bool = False) -> Dict[str, Any]:
    """Run a real Playwright Chromium session interacting with the live React website."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headed)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()
        page.goto(frontend_url, wait_until="networkidle")
        page.wait_for_timeout(500)

        if profile == "human":
            # Real human-like mouse motion & natural typing on Login page
            rng = np.random.default_rng(42)
            x, y = 200.0, 220.0
            vx, vy = 4.0, 2.0
            for i in range(60):
                vx = 0.72 * vx + float(rng.normal(0.0, 3.0)) + 1.6 * math.sin(i * 0.15)
                vy = 0.72 * vy + float(rng.normal(0.0, 2.5)) + 1.3 * math.cos(i * 0.12)
                x = max(20.0, min(1220.0, x + vx))
                y = max(20.0, min(740.0, y + vy))
                page.mouse.move(x, y)
                page.wait_for_timeout(int(rng.integers(16, 26)))

            page.get_by_role("link", name="Sign In", exact=True).click()
            page.wait_for_url("**/login")
            user_input = page.locator('input[type="text"]')
            user_input.click()
            for ch in "analyst":
                page.keyboard.type(ch, delay=int(rng.integers(95, 210)))
            page.wait_for_timeout(4200)  # allow tracker flush
            page.get_by_role("link", name="Protected Vault", exact=True).click()
            page.wait_for_url("**/resources")
            page.wait_for_timeout(1200)
        else:
            # Execute automated bot cursor & mechanical typing inside real browser
            for batch in range(2):
                if profile == "bezier":
                    p0, p1, p2, p3 = (100, 180), (320, 60), (700, 540), (960, 340)
                    for i in range(60):
                        u = i / 59.0
                        x = (1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u ** 2 * p2[0] + u ** 3 * p3[0]
                        y = (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u ** 2 * p2[1] + u ** 3 * p3[1]
                        page.mouse.move(x, y)
                        page.wait_for_timeout(18)
                else:
                    for i in range(60):
                        page.mouse.move(120 + i * 10, 200 + i * 5)
                        page.wait_for_timeout(18)

                # Flush via browser's real tracker
                page.evaluate("() => window.dispatchEvent(new Event('click'))")
                page.wait_for_timeout(3800)

            page.get_by_role("link", name="Protected Vault", exact=True).click()
            page.wait_for_url("**/resources")
            page.wait_for_timeout(1200)

        # Read session ID and query live backend status
        creds = page.evaluate(
            "() => ({sid: sessionStorage.getItem('tg_session_id'), tok: sessionStorage.getItem('tg_session_token')})"
        )
        content = page.content()
        browser.close()

    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10.0) as client:
        hdrs = {"X-Session-Id": creds["sid"], "X-Session-Token": creds["tok"]}
        st = client.get("/api/session/status", headers=hdrs).json()
        vault_code = 403 if "Access Restricted" in content else 200
        return {
            "profile": f"BROWSER:{profile.upper()}",
            "session_id": st["session_id"],
            "session_status": st["status"],
            "trust_score": st["trust_score"],
            "human_prob": st["human_probability"],
            "bot_prob": st["bot_probability"],
            "confidence": st["confidence_level"],
            "action": "BLOCK" if st["status"] == "BLOCKED" else ("CHALLENGE" if st["status"] == "CHALLENGED" else "ALLOW"),
            "vault_http": vault_code,
            "latency_ms": st["latest_inference_ms"],
            "reason": st["latest_reason"],
        }


def print_results_table(results: List[Dict[str, Any]]) -> None:
    print("\n" + "=" * 112)
    print(f"{'PROFILE':22s} {'SESSION ID':16s} {'STATUS':11s} {'TRUST':7s} {'BOT_P':7s} {'CONF':6s} {'VAULT':7s} {'LAT(ms)':8s} {'REASON'}")
    print("-" * 112)
    for r in results:
        vault_txt = "GRANTED" if r["vault_http"] == 200 else f"HTTP {r['vault_http']}"
        print(
            f"{r['profile']:22s} {r['session_id']:16s} {r['session_status']:11s} "
            f"{r['trust_score']:6.1f}  {r['bot_prob']*100:5.1f}%  {r['confidence']:5.2f}  "
            f"{vault_txt:7s} {r['latency_ms']:7.2f}  {r['reason'][:36]}"
        )
    print("=" * 112 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="TRACEGUARD Human vs Bot Visitor Simulator")
    parser.add_argument(
        "--profile",
        default="all",
        choices=["all", "human"] + BOT_PROFILES,
        help="Visitor profile to simulate (default: all)",
    )
    parser.add_argument(
        "--mode",
        default="api",
        choices=["api", "browser"],
        help="Execution mode: fast API telemetry or real Playwright Chromium browser",
    )
    parser.add_argument("--headed", action="store_true", help="Show visible browser window in browser mode")
    parser.add_argument("--backend-url", default="http://127.0.0.1:8000")
    parser.add_argument("--frontend-url", default="http://127.0.0.1:5173")
    args = parser.parse_args()

    profiles = ["human"] + BOT_PROFILES if args.profile == "all" else [args.profile]
    results = []
    for prof in profiles:
        if args.mode == "browser":
            results.append(simulate_via_browser(prof, args.frontend_url, headed=args.headed))
        else:
            results.append(simulate_via_api(prof, args.backend_url))

    print_results_table(results)


if __name__ == "__main__":
    main()
