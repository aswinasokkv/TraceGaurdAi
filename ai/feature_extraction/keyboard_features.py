"""
Keyboard Dynamics Feature Extraction Module (`keyboard_features.py`).

Collects and processes ONLY timing metrics (press duration, release timing,
inter-key intervals, typing speed, pause duration, typing rhythm, and timing
variability). Never stores or inspects key characters, passwords, or text content.
"""

from typing import Any, Dict, List, Sequence
import numpy as np


KEYBOARD_FEATURE_NAMES = [
    "key_press_duration_mean",
    "key_press_duration_std",
    "key_press_duration_cv",
    "key_press_duration_iqr",
    "key_release_interval_mean",
    "key_release_interval_std",
    "inter_key_interval_mean",
    "inter_key_interval_std",
    "inter_key_interval_cv",
    "inter_key_interval_median",
    "typing_speed_kps",
    "pause_count",
    "pause_duration_mean",
    "pause_ratio",
    "typing_rhythm_autocorr",
    "timing_variability",
]


def _safe_cv(arr: np.ndarray) -> float:
    if len(arr) < 2:
        return 0.0
    mean = float(np.mean(arr))
    if abs(mean) < 1e-6:
        return 0.0
    return float(np.std(arr) / abs(mean))


def extract_keyboard_features(
    events: Sequence[Dict[str, Any]],
    pause_threshold_ms: float = 500.0,
) -> Dict[str, float]:
    """
    Extract timing-only keyboard dynamics features from raw keyboard events.

    Supports both pre-paired events containing `key_hold_duration` / `key_interval`
    (as in `traceguard_all_raw_all.csv`) and raw browser `keydown`/`keyup` timestamp
    streams where intervals are computed from event timestamps.
    """
    if not events:
        return {name: 0.0 for name in KEYBOARD_FEATURE_NAMES}

    sorted_events = sorted(events, key=lambda e: float(e.get("timestamp", 0.0)))

    holds: List[float] = []
    ikis: List[float] = []
    keydown_ts: List[float] = []
    keyup_ts: List[float] = []

    for ev in sorted_events:
        etype = str(ev.get("event_type", "")).lower()
        ts = ev.get("timestamp")
        hold = ev.get("key_hold_duration")
        iki = ev.get("key_interval")

        if hold is not None and np.isfinite(float(hold)) and 5.0 <= float(hold) <= 3000.0:
            holds.append(float(hold))
        if iki is not None and np.isfinite(float(iki)) and 0.0 <= float(iki) <= 15000.0:
            ikis.append(float(iki))

        if ts is not None and np.isfinite(float(ts)):
            ts_f = float(ts)
            if etype == "keydown":
                keydown_ts.append(ts_f)
            elif etype == "keyup":
                keyup_ts.append(ts_f)

    # Derive inter-key intervals from keydown timestamps if not explicitly attached
    if len(ikis) < 2 and len(keydown_ts) >= 2:
        derived_ikis = np.diff(keydown_ts)
        ikis = [float(v) for v in derived_ikis if 0.0 <= v <= 15000.0]

    # Derive key release timing intervals (up-to-up)
    release_intervals = np.diff(keyup_ts) if len(keyup_ts) >= 2 else np.empty(0)
    release_intervals = release_intervals[(release_intervals >= 0.0) & (release_intervals <= 15000.0)]

    holds_arr = np.asarray(holds, dtype=np.float64)
    ikis_arr = np.asarray(ikis, dtype=np.float64)

    # Compute pauses uniformly from inter-key intervals >= threshold (no NaN leakage)
    pauses = ikis_arr[ikis_arr >= pause_threshold_ms] if len(ikis_arr) > 0 else np.empty(0)
    active_ikis = ikis_arr[ikis_arr < 5000.0] if len(ikis_arr) > 0 else np.empty(0)

    all_ts = [
        float(ev["timestamp"])
        for ev in sorted_events
        if ev.get("timestamp") is not None and np.isfinite(float(ev["timestamp"]))
    ]
    total_dur_s = max((max(all_ts) - min(all_ts)) / 1000.0, 0.1) if len(all_ts) >= 2 else 1.0
    keystroke_count = max(len(keydown_ts), len(holds), len(ikis) + (1 if len(ikis) > 0 else 0))
    typing_speed_kps = float(keystroke_count / total_dur_s)

    # Lag-1 autocorrelation of inter-key intervals captures rhythm consistency vs human variability
    rhythm_autocorr = 0.0
    if len(active_ikis) >= 4 and np.std(active_ikis[:-1]) > 1e-6 and np.std(active_ikis[1:]) > 1e-6:
        corr = float(np.corrcoef(active_ikis[:-1], active_ikis[1:])[0, 1])
        if np.isfinite(corr):
            rhythm_autocorr = corr

    hold_mean = float(np.mean(holds_arr)) if len(holds_arr) > 0 else 0.0
    hold_std = float(np.std(holds_arr)) if len(holds_arr) > 0 else 0.0
    hold_iqr = (
        float(np.percentile(holds_arr, 75) - np.percentile(holds_arr, 25))
        if len(holds_arr) >= 2
        else 0.0
    )

    iki_mean = float(np.mean(active_ikis)) if len(active_ikis) > 0 else 0.0
    iki_std = float(np.std(active_ikis)) if len(active_ikis) > 0 else 0.0
    iki_med = float(np.median(active_ikis)) if len(active_ikis) > 0 else 0.0

    hold_cv = _safe_cv(holds_arr)
    iki_cv = _safe_cv(active_ikis)

    return {
        "key_press_duration_mean": hold_mean,
        "key_press_duration_std": hold_std,
        "key_press_duration_cv": hold_cv,
        "key_press_duration_iqr": hold_iqr,
        "key_release_interval_mean": float(np.mean(release_intervals)) if len(release_intervals) > 0 else 0.0,
        "key_release_interval_std": float(np.std(release_intervals)) if len(release_intervals) > 0 else 0.0,
        "inter_key_interval_mean": iki_mean,
        "inter_key_interval_std": iki_std,
        "inter_key_interval_cv": iki_cv,
        "inter_key_interval_median": iki_med,
        "typing_speed_kps": typing_speed_kps,
        "pause_count": float(len(pauses)),
        "pause_duration_mean": float(np.mean(pauses)) if len(pauses) > 0 else 0.0,
        "pause_ratio": float(len(pauses) / max(len(ikis_arr), 1)),
        "typing_rhythm_autocorr": rhythm_autocorr,
        "timing_variability": float(0.5 * (hold_cv + iki_cv)),
    }
