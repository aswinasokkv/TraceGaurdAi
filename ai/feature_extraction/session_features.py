"""
Session Behaviour Feature Extraction Module (`session_features.py`).

Captures session-level dynamics: session duration, interaction count, event/request
frequency, repeated action patterns, and anomalous burst/regularity indicators.
"""

from typing import Any, Dict, Sequence
import numpy as np


SESSION_FEATURE_NAMES = [
    "session_duration_s",
    "total_interactions",
    "event_rate_hz",
    "mouse_to_total_ratio",
    "keyboard_to_total_ratio",
    "browser_to_total_ratio",
    "repeated_action_ratio",
    "burstiness_index",
    "zero_pause_ratio",
]


_IGNORED_HARNESS_TYPES = {"task_start", "task_complete"}


def extract_session_features(
    events: Sequence[Dict[str, Any]],
    request_count: int = 0,
) -> Dict[str, float]:
    """
    Extract session-wide temporal and behavioural distribution features.
    Filters out harness-only markers (`task_start`, `task_complete`).
    """
    valid = [
        ev
        for ev in events
        if str(ev.get("event_type", "")).lower() not in _IGNORED_HARNESS_TYPES
    ]
    if not valid:
        return {name: 0.0 for name in SESSION_FEATURE_NAMES}

    ts_list = []
    etypes = []
    mouse_n = 0
    kb_n = 0
    br_n = 0

    for ev in valid:
        mod = str(ev.get("modality", "")).lower()
        etype = str(ev.get("event_type", "")).lower()
        etypes.append(etype)
        if mod == "mouse":
            mouse_n += 1
        elif mod == "keyboard":
            kb_n += 1
        elif mod == "browser":
            br_n += 1

        ts = ev.get("timestamp")
        if ts is not None and np.isfinite(float(ts)):
            ts_list.append(float(ts))

    total = len(valid)
    duration_s = (
        max((max(ts_list) - min(ts_list)) / 1000.0, 0.25) if len(ts_list) >= 2 else 1.0
    )
    eff_interactions = max(total, request_count)

    # Consecutive identical action types (e.g., long unvaried click/key/scroll loops)
    consecutive_same = 0
    for i in range(1, len(etypes)):
        if etypes[i] == etypes[i - 1]:
            consecutive_same += 1
    repeated_ratio = float(consecutive_same / max(total - 1, 1))

    # Temporal burstiness: (sigma - mu) / (sigma + mu) of inter-event intervals
    burstiness = 0.0
    zero_pause_ratio = 0.0
    if len(ts_list) >= 4:
        ts_arr = np.sort(np.asarray(ts_list, dtype=np.float64))
        diffs = np.diff(ts_arr)
        diffs = diffs[diffs >= 0.0]
        if len(diffs) >= 2:
            mu = float(np.mean(diffs))
            sd = float(np.std(diffs))
            if (sd + mu) > 1e-6:
                burstiness = float((sd - mu) / (sd + mu))
            zero_pause_ratio = float(np.mean(diffs < 25.0))

    return {
        "session_duration_s": float(duration_s),
        "total_interactions": float(eff_interactions),
        "event_rate_hz": float(eff_interactions / duration_s),
        "mouse_to_total_ratio": float(mouse_n / max(total, 1)),
        "keyboard_to_total_ratio": float(kb_n / max(total, 1)),
        "browser_to_total_ratio": float(br_n / max(total, 1)),
        "repeated_action_ratio": repeated_ratio,
        "burstiness_index": burstiness,
        "zero_pause_ratio": zero_pause_ratio,
    }
