"""
Train Model 2: Keyboard Behaviour Detection.

Trains a Random Forest classifier on timing-only keyboard dynamics windows AND
benchmarks a sequential BiLSTM over (10, 2) [hold_duration, inter_key_interval]
sequences for comparison. Saves the best validated model as `trained_models/keyboard_model.pkl`.
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.preprocessing.session_splitter import create_or_load_session_splits

PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"


def _build_sequential_keyboard_data(seq_len: int = 10, stride: int = 3):
    """Build (N, 10, 2) [key_hold_duration, key_interval] sequences per session for BiLSTM experiment."""
    splits = create_or_load_session_splits()
    split_lookup = {sid: s for s in ("train", "val", "test") for sid in splits[s]}
    df = pd.read_csv(ROOT_DIR / "traceguard_all_raw_all.csv", low_memory=False)
    kb = df[df["modality"] == "keyboard"].copy()

    buckets = {s: {"X": [], "y": []} for s in ("train", "val", "test")}
    for sid, g in kb.groupby("session_id"):
        target = split_lookup.get(sid)
        if not target:
            continue
        lbl = 1 if str(g["label"].iloc[0]).upper() == "BOT" else 0
        g_s = g.sort_values("timestamp")
        holds = g_s[g_s["event_type"] == "keyup"]["key_hold_duration"].fillna(0.0).values
        ikis = g_s[g_s["event_type"] == "keydown"]["key_interval"].fillna(0.0).values
        n = min(len(holds), len(ikis))
        if n < seq_len:
            continue
        seq = np.column_stack([holds[:n], ikis[:n]]).astype(np.float32)
        for start in range(0, n - seq_len + 1, stride):
            buckets[target]["X"].append(seq[start : start + seq_len])
            buckets[target]["y"].append(lbl)

    out = {}
    for s in ("train", "val", "test"):
        X = np.asarray(buckets[s]["X"], dtype=np.float32)
        y = np.asarray(buckets[s]["y"], dtype=np.int64)
        out[s] = (X, y)
    return out


def train_keyboard_models() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    data = np.load(PROCESSED_DIR / "keyboard_windows.npz", allow_pickle=True)
    X_train, y_train = data["X_train"], data["y_train"]
    X_val, y_val = data["X_val"], data["y_val"]

    # 1. Random Forest baseline on 16 timing dynamics features
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=42,
    )
    rf.fit(X_train, y_train)
    rf_val_prob = rf.predict_proba(X_val)[:, 1]
    rf_val_pred = (rf_val_prob >= 0.5).astype(int)
    rf_metrics = {
        "val_accuracy": float(accuracy_score(y_val, rf_val_pred)),
        "val_f1": float(f1_score(y_val, rf_val_pred, zero_division=0)),
        "val_auc": float(roc_auc_score(y_val, rf_val_prob)) if len(np.unique(y_val)) > 1 else 0.0,
    }

    joblib.dump(rf, MODELS_DIR / "keyboard_model.pkl")

    # 2. Experimental Sequential BiLSTM on (10, 2) keystroke sequences
    seq_data = _build_sequential_keyboard_data()
    X_seq_tr, y_seq_tr = seq_data["train"]
    X_seq_va, y_seq_va = seq_data["val"]

    bilstm_metrics = {}
    if len(X_seq_tr) >= 20 and len(X_seq_va) >= 5:
        tf.keras.utils.set_random_seed(42)
        seq_scaler = StandardScaler()
        seq_scaler.fit(X_seq_tr.reshape(-1, 2))
        X_seq_tr_s = seq_scaler.transform(X_seq_tr.reshape(-1, 2)).reshape(X_seq_tr.shape)
        X_seq_va_s = seq_scaler.transform(X_seq_va.reshape(-1, 2)).reshape(X_seq_va.shape)

        inp = tf.keras.Input(shape=(X_seq_tr.shape[1], 2))
        x = tf.keras.layers.Bidirectional(tf.keras.layers.LSTM(32))(inp)
        x = tf.keras.layers.Dropout(0.3)(x)
        out = tf.keras.layers.Dense(1, activation="sigmoid")(x)
        kb_lstm = tf.keras.Model(inp, out, name="TraceGuard_Keyboard_BiLSTM")
        kb_lstm.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
        kb_lstm.fit(
            X_seq_tr_s,
            y_seq_tr,
            validation_data=(X_seq_va_s, y_seq_va),
            epochs=25,
            batch_size=16,
            verbose=0,
        )
        lstm_prob = kb_lstm.predict(X_seq_va_s, verbose=0).ravel()
        lstm_pred = (lstm_prob >= 0.5).astype(int)
        bilstm_metrics = {
            "val_accuracy": float(accuracy_score(y_seq_va, lstm_pred)),
            "val_f1": float(f1_score(y_seq_va, lstm_pred, zero_division=0)),
            "val_auc": float(roc_auc_score(y_seq_va, lstm_prob)) if len(np.unique(y_seq_va)) > 1 else 0.0,
        }
        kb_lstm.save(MODELS_DIR / "keyboard_bilstm_exp.keras")
        joblib.dump(seq_scaler, MODELS_DIR / "keyboard_seq_scaler.pkl")

    summary = {
        "primary_model": "RandomForestClassifier",
        "model_path": str(MODELS_DIR / "keyboard_model.pkl"),
        "random_forest": rf_metrics,
        "bilstm_experiment": bilstm_metrics,
    }
    print("Keyboard model training complete:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    train_keyboard_models()
