"""
Browser & Session Behaviour Preprocessing Pipeline (`preprocess_browser.py`).

Extracts generalizable sliding-window interaction & timing dynamics features from
real browser/click/scroll/session events (explicitly stripping test-harness markers
`task_start`, `task_complete`, and avoiding leakage from raw session-length counts).
"""

import json
import sys
from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.feature_extraction.browser_features import extract_browser_features
from ai.feature_extraction.session_features import extract_session_features
from ai.preprocessing.session_splitter import create_or_load_session_splits


PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"

# Generalizable browser + session dynamics feature vector (excludes raw navigation_count,
# total_interactions, and modality-count ratios so login/form pages aren't penalized)
BROWSER_SESSION_FEATURE_NAMES = [
    "click_frequency_hz",
    "click_interval_mean_ms",
    "click_interval_std_ms",
    "click_interval_cv",
    "scroll_speed_mean",
    "scroll_speed_std",
    "scroll_interval_mean_ms",
    "scroll_interval_cv",
    "interaction_frequency_hz",
    "repeated_pattern_score",
    "event_rate_hz",
    "repeated_action_ratio",
    "burstiness_index",
    "zero_pause_ratio",
]


def extract_combined_browser_session_vector(events: List[Dict]) -> List[float]:
    browser_evs = [e for e in events if e.get("modality") == "browser"]
    mouse_evs = [e for e in events if e.get("modality") == "mouse"]
    b_feats = extract_browser_features(browser_evs, mouse_evs)
    s_feats = extract_session_features(events)
    merged = {**b_feats, **s_feats}
    return [float(merged[name]) for name in BROWSER_SESSION_FEATURE_NAMES]


def _build_browser_session_windows(
    session_df: pd.DataFrame,
    window_size: int = 80,
    stride: int = 30,
) -> List[List[float]]:
    clean = session_df[~session_df["event_type"].isin(["task_start", "task_complete"])].sort_values("timestamp")
    records = []
    for row in clean.itertuples(index=False):
        records.append(
            {
                "modality": row.modality,
                "event_type": row.event_type,
                "timestamp": float(row.timestamp),
                "scroll_speed": None if pd.isna(row.scroll_speed) else float(row.scroll_speed),
                "scroll_delta_y": None if pd.isna(row.scroll_delta_y) else float(row.scroll_delta_y),
            }
        )

    if len(records) < 20:
        return []
    if len(records) <= window_size:
        return [extract_combined_browser_session_vector(records)]

    rows = []
    for start in range(0, len(records) - window_size + 1, stride):
        sl = records[start : start + window_size]
        rows.append(extract_combined_browser_session_vector(sl))
    # Also include full session slice
    rows.append(extract_combined_browser_session_vector(records))
    return rows


def run_preprocess_browser() -> Dict[str, object]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    splits = create_or_load_session_splits()
    split_lookup = {sid: s for s in ("train", "val", "test") for sid in splits[s]}

    df = pd.read_csv(ROOT_DIR / "traceguard_all_raw_all.csv", low_memory=False)
    buckets = {
        "train": {"X": [], "y": [], "sid": []},
        "val": {"X": [], "y": [], "sid": []},
        "test": {"X": [], "y": [], "sid": []},
    }

    for sid, g in df.groupby("session_id"):
        target = split_lookup.get(sid)
        if not target:
            continue
        label_int = 1 if str(g["label"].iloc[0]).upper() == "BOT" else 0
        wins = _build_browser_session_windows(g)
        for w in wins:
            buckets[target]["X"].append(w)
            buckets[target]["y"].append(label_int)
            buckets[target]["sid"].append(sid)

    X_train = np.asarray(buckets["train"]["X"], dtype=np.float32)
    y_train = np.asarray(buckets["train"]["y"], dtype=np.int64)
    sid_train = np.asarray(buckets["train"]["sid"], dtype=object)

    X_val = np.asarray(buckets["val"]["X"], dtype=np.float32)
    y_val = np.asarray(buckets["val"]["y"], dtype=np.int64)
    sid_val = np.asarray(buckets["val"]["sid"], dtype=object)

    X_test = np.asarray(buckets["test"]["X"], dtype=np.float32)
    y_test = np.asarray(buckets["test"]["y"], dtype=np.int64)
    sid_test = np.asarray(buckets["test"]["sid"], dtype=object)

    scaler = StandardScaler()
    scaler.fit(X_train)

    X_train_s = scaler.transform(X_train).astype(np.float32)
    X_val_s = scaler.transform(X_val).astype(np.float32)
    X_test_s = scaler.transform(X_test).astype(np.float32)

    joblib.dump(scaler, MODELS_DIR / "browser_scaler.pkl")
    (MODELS_DIR / "browser_config.json").write_text(
        json.dumps(
            {
                "features": BROWSER_SESSION_FEATURE_NAMES,
                "window_size": 80,
                "stride": 30,
                "scaler_type": "StandardScaler",
            },
            indent=2,
        )
    )

    np.savez(
        PROCESSED_DIR / "browser_windows.npz",
        X_train=X_train_s,
        y_train=y_train,
        sid_train=sid_train,
        X_val=X_val_s,
        y_val=y_val,
        sid_val=sid_val,
        X_test=X_test_s,
        y_test=y_test,
        sid_test=sid_test,
    )

    summary = {
        "train_shape": list(X_train_s.shape),
        "train_bot_ratio": float(np.mean(y_train)),
        "val_shape": list(X_val_s.shape),
        "val_bot_ratio": float(np.mean(y_val)),
        "test_shape": list(X_test_s.shape),
        "test_bot_ratio": float(np.mean(y_test)),
    }
    print("Browser+Session preprocessing complete:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_preprocess_browser()
