"""
Keyboard Dynamics Preprocessing Pipeline (`preprocess_keyboard.py`).

1. Extracts timing-only sliding windows (~12 keystrokes = 24 events, stride 6)
   from `traceguard_all_raw_all.csv` using session-level splits.
2. Fits StandardScaler strictly on training windows and saves `trained_models/keyboard_scaler.pkl`.
3. Separately preprocesses CMU Keystroke human authentication samples into the
   compatible 16-feature timing vector for independent human false-positive evaluation.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.feature_extraction.keyboard_features import (
    KEYBOARD_FEATURE_NAMES,
    extract_keyboard_features,
)
from ai.preprocessing.session_splitter import create_or_load_session_splits


PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"


def _build_keyboard_windows(
    events: List[Dict],
    window_events: int = 24,
    stride: int = 6,
) -> List[List[float]]:
    if len(events) < 10:
        return []
    rows = []
    if len(events) <= window_events:
        feats = extract_keyboard_features(events)
        rows.append([feats[name] for name in KEYBOARD_FEATURE_NAMES])
        return rows

    for start in range(0, len(events) - window_events + 1, stride):
        sl = events[start : start + window_events]
        feats = extract_keyboard_features(sl)
        rows.append([feats[name] for name in KEYBOARD_FEATURE_NAMES])
    return rows


def _extract_cmu_human_eval(cmu_csv: Path, max_rows: int = 500) -> np.ndarray:
    """
    Convert CMU Keystroke timing vectors (H.* hold times, UD.* flight times in seconds)
    into the 16-feature milliseconds representation for auxiliary human evaluation.
    """
    if not cmu_csv.exists():
        return np.zeros((0, len(KEYBOARD_FEATURE_NAMES)), dtype=np.float32)

    df = pd.read_csv(cmu_csv)
    h_cols = [c for c in df.columns if c.startswith("H.")]
    ud_cols = [c for c in df.columns if c.startswith("UD.")]

    # Sample evenly across all 51 human subjects
    step = max(1, len(df) // max_rows)
    sub = df.iloc[::step].head(max_rows)

    vectors = []
    for _, row in sub.iterrows():
        holds = row[h_cols].values.astype(np.float64) * 1000.0
        uds = row[ud_cols].values.astype(np.float64) * 1000.0
        # Build synthetic timing-only event sequence preserving exact hold/IKI values
        t = 0.0
        events = []
        for idx, h in enumerate(holds):
            iki = float(max(0.0, uds[idx - 1])) if idx > 0 and idx - 1 < len(uds) else None
            if iki is not None:
                t += iki
            events.append({"event_type": "keydown", "timestamp": t, "key_interval": iki})
            t += float(max(5.0, h))
            events.append({"event_type": "keyup", "timestamp": t, "key_hold_duration": float(max(5.0, h))})
        feats = extract_keyboard_features(events)
        vectors.append([feats[name] for name in KEYBOARD_FEATURE_NAMES])

    return np.asarray(vectors, dtype=np.float32)


def run_preprocess_keyboard() -> Dict[str, object]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    splits = create_or_load_session_splits()
    split_lookup = {sid: s for s in ("train", "val", "test") for sid in splits[s]}

    df = pd.read_csv(ROOT_DIR / "traceguard_all_raw_all.csv", low_memory=False)
    kb_df = df[df["modality"] == "keyboard"].copy()

    buckets = {
        "train": {"X": [], "y": [], "sid": []},
        "val": {"X": [], "y": [], "sid": []},
        "test": {"X": [], "y": [], "sid": []},
    }

    for sid, g in kb_df.groupby("session_id"):
        target = split_lookup.get(sid)
        if not target:
            continue
        label_int = 1 if str(g["label"].iloc[0]).upper() == "BOT" else 0
        g_sorted = g.sort_values("timestamp")
        events = g_sorted[["event_type", "timestamp", "key_hold_duration", "key_interval"]].to_dict("records")
        # Replace NaN with None for clean dict consumption
        clean_events = [
            {
                "event_type": ev["event_type"],
                "timestamp": ev["timestamp"],
                "key_hold_duration": None if pd.isna(ev["key_hold_duration"]) else float(ev["key_hold_duration"]),
                "key_interval": None if pd.isna(ev["key_interval"]) else float(ev["key_interval"]),
            }
            for ev in events
        ]
        wins = _build_keyboard_windows(clean_events)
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

    joblib.dump(scaler, MODELS_DIR / "keyboard_scaler.pkl")
    (MODELS_DIR / "keyboard_config.json").write_text(
        json.dumps(
            {
                "features": KEYBOARD_FEATURE_NAMES,
                "window_events": 24,
                "stride": 6,
                "scaler_type": "StandardScaler",
            },
            indent=2,
        )
    )

    np.savez(
        PROCESSED_DIR / "keyboard_windows.npz",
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

    X_cmu = _extract_cmu_human_eval(ROOT_DIR / "datasets" / "raw" / "cmu_keystroke" / "DSL-StrongPasswordData.csv")
    X_cmu_s = scaler.transform(X_cmu).astype(np.float32) if len(X_cmu) > 0 else X_cmu
    np.savez(PROCESSED_DIR / "cmu_human_eval.npz", X=X_cmu_s)

    summary = {
        "train_shape": list(X_train_s.shape),
        "train_bot_ratio": float(np.mean(y_train)),
        "val_shape": list(X_val_s.shape),
        "val_bot_ratio": float(np.mean(y_val)),
        "test_shape": list(X_test_s.shape),
        "test_bot_ratio": float(np.mean(y_test)),
        "cmu_eval_shape": list(X_cmu_s.shape),
    }
    print("Keyboard preprocessing complete:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_preprocess_keyboard()
