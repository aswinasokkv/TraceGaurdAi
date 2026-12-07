"""
Mouse Dynamics Preprocessing Pipeline (`preprocess_mouse.py`).

1. Processes `traceguard_all_raw_all.csv` mouse streams into (N, 50, 7) sliding-window
   sequences using session-level train/val/test boundaries.
2. Fits a RobustScaler strictly on training windows and saves `trained_models/mouse_scaler.pkl`.
3. Independently preprocesses Balabit Mouse Dynamics human RDP sessions for
   auxiliary human baseline / false-positive evaluation (without mixing labels).
"""

import glob
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.feature_extraction.mouse_features import (
    MOUSE_SEQUENCE_FEATURES,
    SEQUENCE_LENGTH,
    build_mouse_sliding_windows,
)
from ai.preprocessing.session_splitter import create_or_load_session_splits


PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"


def _extract_custom_mouse_splits(
    csv_path: Path,
    splits: Dict[str, List[str]],
    seq_len: int = SEQUENCE_LENGTH,
    stride: int = 10,
) -> Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    df = pd.read_csv(csv_path, low_memory=False)
    mouse_df = df[(df["modality"] == "mouse") & (df["event_type"] == "mousemove")].copy()

    split_lookup = {}
    for split_name in ("train", "val", "test"):
        for sid in splits[split_name]:
            split_lookup[sid] = split_name

    buckets = {
        "train": {"X": [], "y": [], "sid": []},
        "val": {"X": [], "y": [], "sid": []},
        "test": {"X": [], "y": [], "sid": []},
    }

    for sid, g in mouse_df.groupby("session_id"):
        target_split = split_lookup.get(sid)
        if not target_split:
            continue
        label_int = 1 if str(g["label"].iloc[0]).upper() == "BOT" else 0
        events = g[["x_position", "y_position", "timestamp"]].to_dict("records")
        wins = build_mouse_sliding_windows(events, seq_len=seq_len, stride=stride)
        if len(wins) == 0:
            continue
        buckets[target_split]["X"].append(wins)
        buckets[target_split]["y"].append(np.full(len(wins), label_int, dtype=np.int64))
        buckets[target_split]["sid"].extend([sid] * len(wins))

    out = {}
    for s in ("train", "val", "test"):
        X = np.concatenate(buckets[s]["X"], axis=0) if buckets[s]["X"] else np.zeros((0, seq_len, len(MOUSE_SEQUENCE_FEATURES)), dtype=np.float32)
        y = np.concatenate(buckets[s]["y"], axis=0) if buckets[s]["y"] else np.zeros((0,), dtype=np.int64)
        sid_arr = np.asarray(buckets[s]["sid"], dtype=object)
        out[s] = (X, y, sid_arr)
    return out


def _extract_balabit_human_eval(
    balabit_dir: Path,
    max_sessions: int = 30,
    max_windows_per_session: int = 20,
) -> Tuple[np.ndarray, np.ndarray]:
    """Preprocess a representative subset of Balabit human RDP sessions for false-positive benchmarking."""
    train_files = sorted(glob.glob(str(balabit_dir / "training_files" / "user*" / "*")))
    if not train_files:
        return np.zeros((0, SEQUENCE_LENGTH, len(MOUSE_SEQUENCE_FEATURES)), dtype=np.float32), np.zeros((0,), dtype=object)

    windows_list = []
    sids = []
    for fpath in train_files[:max_sessions]:
        d = pd.read_csv(fpath).drop_duplicates()
        # Filter RDP sentinel coordinates (e.g., 65535) and non-move states
        d = d[(d["x"] <= 5000) & (d["y"] <= 5000) & (d["state"].isin(["Move", "Drag"]))]
        if len(d) < SEQUENCE_LENGTH:
            continue
        # Convert Balabit seconds to ms
        events = [
            {"x": float(row.x), "y": float(row.y), "timestamp": float(row._2) * 1000.0}
            for row in d[["x", "y", "client timestamp"]].itertuples(index=False)
        ]
        wins = build_mouse_sliding_windows(events, seq_len=SEQUENCE_LENGTH, stride=25)
        if len(wins) > 0:
            wins = wins[:max_windows_per_session]
            windows_list.append(wins)
            sids.extend([Path(fpath).name] * len(wins))

    if not windows_list:
        return np.zeros((0, SEQUENCE_LENGTH, len(MOUSE_SEQUENCE_FEATURES)), dtype=np.float32), np.zeros((0,), dtype=object)
    return np.concatenate(windows_list, axis=0), np.asarray(sids, dtype=object)


def run_preprocess_mouse() -> Dict[str, object]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    splits = create_or_load_session_splits()
    data = _extract_custom_mouse_splits(ROOT_DIR / "traceguard_all_raw_all.csv", splits)

    X_train, y_train, sid_train = data["train"]
    X_val, y_val, sid_val = data["val"]
    X_test, y_test, sid_test = data["test"]

    # Fit RobustScaler ONLY on training split
    n_feat = X_train.shape[-1]
    scaler = RobustScaler()
    scaler.fit(X_train.reshape(-1, n_feat))

    def _scale(arr: np.ndarray) -> np.ndarray:
        if len(arr) == 0:
            return arr
        s = scaler.transform(arr.reshape(-1, n_feat)).reshape(arr.shape)
        return np.clip(s, -15.0, 15.0).astype(np.float32)

    X_train_s = _scale(X_train)
    X_val_s = _scale(X_val)
    X_test_s = _scale(X_test)

    joblib.dump(scaler, MODELS_DIR / "mouse_scaler.pkl")
    (MODELS_DIR / "mouse_config.json").write_text(
        json.dumps(
            {
                "sequence_length": SEQUENCE_LENGTH,
                "features": MOUSE_SEQUENCE_FEATURES,
                "stride": 10,
                "scaler_type": "RobustScaler",
                "clip_range": [-15.0, 15.0],
            },
            indent=2,
        )
    )

    np.savez(
        PROCESSED_DIR / "mouse_windows.npz",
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

    # Auxiliary Balabit human baseline
    X_bal, sid_bal = _extract_balabit_human_eval(ROOT_DIR / "datasets" / "raw" / "balabit")
    X_bal_s = _scale(X_bal) if len(X_bal) > 0 else X_bal
    np.savez(PROCESSED_DIR / "balabit_human_eval.npz", X=X_bal_s, sid=sid_bal)

    summary = {
        "train_shape": list(X_train_s.shape),
        "train_bot_ratio": float(np.mean(y_train)) if len(y_train) else 0.0,
        "val_shape": list(X_val_s.shape),
        "val_bot_ratio": float(np.mean(y_val)) if len(y_val) else 0.0,
        "test_shape": list(X_test_s.shape),
        "test_bot_ratio": float(np.mean(y_test)) if len(y_test) else 0.0,
        "balabit_eval_shape": list(X_bal_s.shape),
    }
    print("Mouse preprocessing complete:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_preprocess_mouse()
