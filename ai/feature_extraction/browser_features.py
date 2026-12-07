"""
Browser Interaction Feature Extraction Module (`browser_features.py`).

Extracts genuine user-interaction timing dynamics: click frequency, click intervals,
scroll speed, scroll intervals, navigation timing, interaction frequency, and
repeated interaction regularity. Intentionally ignores test-harness metadata such as
`task_start`, `task_complete`, and `task_id`.
"""

from typing import Any, Dict, List, Sequence
import numpy as np


BROWSER_FEATURE_NAMES = [
    "click_frequency_hz",
    "click_interval_mean_ms",
    "click_interval_std_ms",
    "click_interval_cv",
    "scroll_speed_mean",
    "scroll_speed_std",
    "scroll_interval_mean_ms",
    "scroll_interval_cv",
    "navigation_count",
    "navigation_interval_mean_ms",
    "interaction_frequency_hz",
    "repeated_pattern_score",
]


_IGNORED_HARNESS_TYPES = {"task_start", "task_complete"}


def _interval_stats(timestamps: List[float]) -> tuple[float, float, float]:
    if len(timestamps) < 2:
        return 0.0, 0.0, 0.0
    ts = np.sort(np.asarray(timestamps, dtype=np.float64))
    diffs = np.diff(ts)
    diffs = diffs[(diffs >= 0.0) & (diffs <= 60000.0)]
    if len(diffs) == 0:
        return 0.0, 0.0, 0.0
    mean = float(np.mean(diffs))
    std = float(np.std(diffs))
    cv = float(std / max(mean, 1e-6))
    return mean, std, cv


def _repeated_regularity_score(intervals: np.ndarray) -> float:
    """
    Measure how mechanically repetitive action intervals are in [0, 1].
    Bots executing fixed timers produce tightly clustered intervals (low normalized MAD).
    """
    if len(intervals) < 3:
        return 0.0
    med = float(np.median(intervals))
    if med < 1e-3:
        return 1.0
    mad = float(np.median(np.abs(intervals - med)))
    rel_dispersion = mad / med
    # Score close to 1.0 when dispersion is near 0 (robotic precision)
    return float(np.clip(1.0 / (1.0 + 4.0 * rel_dispersion), 0.0, 1.0))


def extract_browser_features(
    browser_events: Sequence[Dict[str, Any]],
    mouse_events: Sequence[Dict[str, Any]] = (),
) -> Dict[str, float]:
    """
    Extract browser-level click, scroll, navigation, and interaction rhythm features.
    Merges mouse `click`/`wheel` timestamps when browser events don't duplicate them.
    """
    filtered_browser = [
        ev
        for ev in browser_events
        if str(ev.get("event_type", "")).lower() not in _IGNORED_HARNESS_TYPES
    ]

    click_ts: List[float] = []
    scroll_ts: List[float] = []
    scroll_speeds: List[float] = []
    nav_ts: List[float] = []
    all_ts: List[float] = []

    for ev in filtered_browser:
        etype = str(ev.get("event_type", "")).lower()
        ts = ev.get("timestamp")
        if ts is None or not np.isfinite(float(ts)):
            continue
        ts_f = float(ts)
        all_ts.append(ts_f)

        if etype in {"click", "button_click", "mousedown"}:
            click_ts.append(ts_f)
        elif etype in {"scroll", "wheel"}:
            scroll_ts.append(ts_f)
            spd = ev.get("scroll_speed")
            if spd is not None and np.isfinite(float(spd)):
                scroll_speeds.append(abs(float(spd)))
            elif ev.get("scroll_delta_y") is not None and np.isfinite(float(ev["scroll_delta_y"])):
                scroll_speeds.append(abs(float(ev["scroll_delta_y"])))
        elif etype == "navigation":
            nav_ts.append(ts_f)

    # Also incorporate mouse-stream click & wheel events if separate from browser events
    for ev in mouse_events:
        etype = str(ev.get("event_type", "")).lower()
        ts = ev.get("timestamp")
        if ts is None or not np.isfinite(float(ts)):
            continue
        ts_f = float(ts)
        if etype == "click":
            if not any(abs(ts_f - ct) < 25.0 for ct in click_ts):
                click_ts.append(ts_f)
                all_ts.append(ts_f)
        elif etype == "wheel":
            if not any(abs(ts_f - st) < 25.0 for st in scroll_ts):
                scroll_ts.append(ts_f)
                all_ts.append(ts_f)
                if ev.get("scroll_delta_y") is not None and np.isfinite(float(ev["scroll_delta_y"])):
                    scroll_speeds.append(abs(float(ev["scroll_delta_y"])))

    duration_s = (
        max((max(all_ts) - min(all_ts)) / 1000.0, 0.25) if len(all_ts) >= 2 else 1.0
    )

    c_mean, c_std, c_cv = _interval_stats(click_ts)
    s_mean, _, s_cv = _interval_stats(scroll_ts)
    n_mean, _, _ = _interval_stats(nav_ts)

    all_sorted = np.sort(np.asarray(all_ts, dtype=np.float64)) if len(all_ts) >= 2 else np.empty(0)
    all_diffs = np.diff(all_sorted) if len(all_sorted) >= 2 else np.empty(0)
    all_diffs = all_diffs[(all_diffs > 0.0) & (all_diffs <= 60000.0)]

    return {
        "click_frequency_hz": float(len(click_ts) / duration_s),
        "click_interval_mean_ms": c_mean,
        "click_interval_std_ms": c_std,
        "click_interval_cv": c_cv,
        "scroll_speed_mean": float(np.mean(scroll_speeds)) if scroll_speeds else 0.0,
        "scroll_speed_std": float(np.std(scroll_speeds)) if scroll_speeds else 0.0,
        "scroll_interval_mean_ms": s_mean,
        "scroll_interval_cv": s_cv,
        "navigation_count": float(len(nav_ts)),
        "navigation_interval_mean_ms": n_mean,
        "interaction_frequency_hz": float(len(all_ts) / duration_s),
        "repeated_pattern_score": _repeated_regularity_score(all_diffs),
    }
