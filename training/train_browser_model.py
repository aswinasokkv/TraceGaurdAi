"""
Train Model 3: Browser Interaction & Session Anomaly Detection.

Trains and compares:
  1. RandomForestClassifier (supervised browser + session dynamics)
  2. IsolationForest (unsupervised anomaly detector fit on HUMAN training windows only)

Saves `trained_models/browser_model.pkl` (Random Forest) and
`trained_models/session_anomaly_model.pkl` (Isolation Forest).
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"


def isolation_anomaly_to_prob(iso_model: IsolationForest, X: np.ndarray) -> np.ndarray:
    """
    Convert IsolationForest decision_function (higher = more normal/human)
    to a continuous [0, 1] anomaly score (higher = more anomalous).
    """
    raw_scores = iso_model.decision_function(X)
    return 1.0 / (1.0 + np.exp(4.0 * raw_scores))


def train_browser_models() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    data = np.load(PROCESSED_DIR / "browser_windows.npz", allow_pickle=True)
    X_train, y_train = data["X_train"], data["y_train"]
    X_val, y_val = data["X_val"], data["y_val"]

    # 1. Supervised Random Forest on browser + session dynamics
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=4,
        class_weight="balanced",
        random_state=42,
    )
    rf.fit(X_train, y_train)
    rf_val_prob = rf.predict_proba(X_val)[:, 1]
    rf_val_pred = (rf_val_prob >= 0.5).astype(int)

    # 2. Unsupervised Isolation Forest trained exclusively on verified HUMAN windows
    X_train_human = X_train[y_train == 0]
    iso = IsolationForest(
        n_estimators=200,
        contamination=0.05,
        random_state=42,
    )
    iso.fit(X_train_human)
    iso_val_score = isolation_anomaly_to_prob(iso, X_val)
    iso_val_pred = (iso.predict(X_val) == -1).astype(int)

    joblib.dump(rf, MODELS_DIR / "browser_model.pkl")
    joblib.dump(iso, MODELS_DIR / "session_anomaly_model.pkl")

    summary = {
        "browser_model_path": str(MODELS_DIR / "browser_model.pkl"),
        "anomaly_model_path": str(MODELS_DIR / "session_anomaly_model.pkl"),
        "random_forest": {
            "val_accuracy": float(accuracy_score(y_val, rf_val_pred)),
            "val_f1": float(f1_score(y_val, rf_val_pred, zero_division=0)),
            "val_auc": float(roc_auc_score(y_val, rf_val_prob)) if len(np.unique(y_val)) > 1 else 0.0,
        },
        "isolation_forest": {
            "val_accuracy": float(accuracy_score(y_val, iso_val_pred)),
            "val_f1": float(f1_score(y_val, iso_val_pred, zero_division=0)),
            "val_auc": float(roc_auc_score(y_val, iso_val_score)) if len(np.unique(y_val)) > 1 else 0.0,
        },
    }
    print("Browser & Session model training complete:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    train_browser_models()
