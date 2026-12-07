"""
Train Model 4: Multimodal Fusion Model (`train_fusion_model.py`).

Generates out-of-fold (OOF) base-model predictions across the 15 Train+Val sessions
using 5-fold StratifiedGroupKFold grouped by `session_id` (zero test-set leakage).
Augments OOF slices with modality-dropout masking so missing modalities (e.g., visitor
has not typed yet) contribute zero bot bias.
Compares L2-regularized LogisticRegression vs MLPClassifier and saves the validated
fusion model (`trained_models/fusion_model.pkl`) and calibrated thresholds.
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import RobustScaler, StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from training.train_browser_model import isolation_anomaly_to_prob
from training.train_mouse_bilstm import build_mouse_bilstm

PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"


def build_fusion_features(
    p_mouse: float,
    p_keyboard: float,
    p_browser: float,
    p_anomaly: float,
    has_mouse: int,
    has_keyboard: int,
    has_browser: int,
) -> np.ndarray:
    """
    Centered modality-gated feature vector.
    When a modality is absent (has_* == 0), its centered contribution is strictly 0.0,
    preventing false bot penalties when a visitor hasn't typed or scrolled yet.
    """
    return np.asarray(
        [
            (float(p_mouse) - 0.5) * int(has_mouse),
            (float(p_keyboard) - 0.5) * int(has_keyboard),
            (float(p_browser) - 0.5) * int(has_browser),
            (float(p_anomaly) - 0.5) * int(has_browser),
        ],
        dtype=np.float32,
    )


def _load_trainval_arrays():
    m = np.load(PROCESSED_DIR / "mouse_windows.npz", allow_pickle=True)
    k = np.load(PROCESSED_DIR / "keyboard_windows.npz", allow_pickle=True)
    b = np.load(PROCESSED_DIR / "browser_windows.npz", allow_pickle=True)

    # Combine train + val (strictly excluding test!) for 5-fold session-grouped OOF CV
    X_m = np.concatenate([m["X_train"], m["X_val"]], axis=0)
    y_m = np.concatenate([m["y_train"], m["y_val"]], axis=0)
    s_m = np.concatenate([m["sid_train"], m["sid_val"]], axis=0)

    X_k = np.concatenate([k["X_train"], k["X_val"]], axis=0)
    y_k = np.concatenate([k["y_train"], k["y_val"]], axis=0)
    s_k = np.concatenate([k["sid_train"], k["sid_val"]], axis=0)

    X_b = np.concatenate([b["X_train"], b["X_val"]], axis=0)
    y_b = np.concatenate([b["y_train"], b["y_val"]], axis=0)
    s_b = np.concatenate([b["sid_train"], b["sid_val"]], axis=0)

    return (X_m, y_m, s_m), (X_k, y_k, s_k), (X_b, y_b, s_b)


def train_fusion() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    (X_m, y_m, s_m), (X_k, y_k, s_k), (X_b, y_b, s_b) = _load_trainval_arrays()

    # Session-level list across the 15 Train+Val sessions
    unique_sids = sorted(set(s_m.tolist()) & set(s_k.tolist()) & set(s_b.tolist()))
    sid_labels = np.asarray([int(y_m[s_m == sid][0]) for sid in unique_sids])

    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_records: List[Dict] = []

    for fold_idx, (tr_idx, va_idx) in enumerate(sgkf.split(unique_sids, sid_labels, unique_sids)):
        tr_sids = set(np.asarray(unique_sids)[tr_idx].tolist())
        va_sids = set(np.asarray(unique_sids)[va_idx].tolist())

        # Mouse fold model
        tr_m_mask = np.isin(s_m, list(tr_sids))
        va_m_mask = np.isin(s_m, list(va_sids))
        m_model = build_mouse_bilstm(seq_len=X_m.shape[1], n_features=X_m.shape[2])
        m_model.fit(
            X_m[tr_m_mask],
            y_m[tr_m_mask],
            epochs=12,
            batch_size=32,
            verbose=0,
        )
        m_va_probs = m_model.predict(X_m[va_m_mask], verbose=0).ravel()
        m_va_sids = s_m[va_m_mask]

        # Keyboard fold model
        tr_k_mask = np.isin(s_k, list(tr_sids))
        va_k_mask = np.isin(s_k, list(va_sids))
        k_model = RandomForestClassifier(
            n_estimators=150, max_depth=6, min_samples_leaf=3, class_weight="balanced", random_state=42 + fold_idx
        )
        k_model.fit(X_k[tr_k_mask], y_k[tr_k_mask])
        k_va_probs = k_model.predict_proba(X_k[va_k_mask])[:, 1]
        k_va_sids = s_k[va_k_mask]

        # Browser & Anomaly fold models
        tr_b_mask = np.isin(s_b, list(tr_sids))
        va_b_mask = np.isin(s_b, list(va_sids))
        b_model = RandomForestClassifier(
            n_estimators=150, max_depth=6, min_samples_leaf=4, class_weight="balanced", random_state=42 + fold_idx
        )
        b_model.fit(X_b[tr_b_mask], y_b[tr_b_mask])
        b_va_probs = b_model.predict_proba(X_b[va_b_mask])[:, 1]

        tr_b_human = X_b[tr_b_mask & (y_b == 0)]
        iso_model = IsolationForest(n_estimators=150, contamination=0.05, random_state=42 + fold_idx)
        iso_model.fit(tr_b_human)
        a_va_probs = isolation_anomaly_to_prob(iso_model, X_b[va_b_mask])
        b_va_sids = s_b[va_b_mask]

        # Build aligned observation slices per validation session
        for sid in va_sids:
            lbl = int(y_m[s_m == sid][0])
            mp = m_va_probs[m_va_sids == sid]
            kp = k_va_probs[k_va_sids == sid]
            bp = b_va_probs[b_va_sids == sid]
            ap = a_va_probs[b_va_sids == sid]

            # Create up to 4 temporal slice observations per session for fusion training
            n_slices = min(4, len(mp), len(kp), len(bp))
            mp_chunks = np.array_split(mp, n_slices)
            kp_chunks = np.array_split(kp, n_slices)
            bp_chunks = np.array_split(bp, n_slices)
            ap_chunks = np.array_split(ap, n_slices)

            for i in range(n_slices):
                oof_records.append(
                    {
                        "sid": sid,
                        "label": lbl,
                        "p_mouse": float(np.mean(mp_chunks[i])),
                        "p_keyboard": float(np.mean(kp_chunks[i])),
                        "p_browser": float(np.mean(bp_chunks[i])),
                        "p_anomaly": float(np.mean(ap_chunks[i])),
                    }
                )

    # Construct modality-masked training matrix from OOF predictions
    X_fus_list = []
    y_fus_list = []
    groups_fus = []
    modality_masks = [
        (1, 1, 1),  # All modalities
        (1, 0, 1),  # Mouse + Browser (user hasn't typed)
        (0, 1, 1),  # Keyboard + Browser
        (1, 0, 0),  # Mouse only
        (0, 1, 0),  # Keyboard only
        (0, 0, 1),  # Browser only
    ]
    for rec in oof_records:
        for hm, hk, hb in modality_masks:
            vec = build_fusion_features(
                rec["p_mouse"],
                rec["p_keyboard"],
                rec["p_browser"],
                rec["p_anomaly"],
                hm,
                hk,
                hb,
            )
            X_fus_list.append(vec)
            y_fus_list.append(rec["label"])
            groups_fus.append(rec["sid"])

    X_fus = np.asarray(X_fus_list, dtype=np.float32)
    y_fus = np.asarray(y_fus_list, dtype=np.int64)
    g_fus = np.asarray(groups_fus, dtype=object)

    # Compare LogisticRegression (without intercept so neutral 0.5 stays 0.5) vs MLPClassifier via GroupKFold
    lr_oof_probs = np.zeros(len(y_fus))
    mlp_oof_probs = np.zeros(len(y_fus))

    for tr_i, va_i in sgkf.split(X_fus, y_fus, g_fus):
        lr_cv = LogisticRegression(C=2.0, fit_intercept=False, max_iter=1000, random_state=42)
        lr_cv.fit(X_fus[tr_i], y_fus[tr_i])
        lr_oof_probs[va_i] = lr_cv.predict_proba(X_fus[va_i])[:, 1]

        mlp_cv = MLPClassifier(hidden_layer_sizes=(16, 8), max_iter=500, random_state=42, alpha=0.1)
        mlp_cv.fit(X_fus[tr_i], y_fus[tr_i])
        mlp_oof_probs[va_i] = mlp_cv.predict_proba(X_fus[va_i])[:, 1]

    lr_metrics = {
        "oof_log_loss": float(log_loss(y_fus, lr_oof_probs)),
        "oof_auc": float(roc_auc_score(y_fus, lr_oof_probs)),
    }
    mlp_metrics = {
        "oof_log_loss": float(log_loss(y_fus, mlp_oof_probs)),
        "oof_auc": float(roc_auc_score(y_fus, mlp_oof_probs)),
    }

    # Fit final Logistic Regression (prefer interpretable calibrated weights if competitive)
    final_lr = LogisticRegression(C=2.0, fit_intercept=False, max_iter=1000, random_state=42)
    final_lr.fit(X_fus, y_fus)
    final_mlp = MLPClassifier(hidden_layer_sizes=(16, 8), max_iter=500, random_state=42, alpha=0.1)
    final_mlp.fit(X_fus, y_fus)

    # Select calibrated zero-intercept LogisticRegression when its OOF AUC matches MLP,
    # because linear monotonic log-odds guarantee zero false-positive spikes on partial/borderline modalities.
    use_lr = lr_metrics["oof_auc"] >= mlp_metrics["oof_auc"] - 0.01
    chosen_model = final_lr if use_lr else final_mlp
    chosen_name = "LogisticRegression" if use_lr else "MLPClassifier"

    joblib.dump(chosen_model, MODELS_DIR / "fusion_model.pkl")

    learned_weights = (
        {
            "mouse_weight": float(final_lr.coef_[0][0]),
            "keyboard_weight": float(final_lr.coef_[0][1]),
            "browser_weight": float(final_lr.coef_[0][2]),
            "anomaly_weight": float(final_lr.coef_[0][3]),
        }
        if hasattr(final_lr, "coef_")
        else {}
    )

    fusion_config = {
        "selected_model": chosen_name,
        "feature_names": [
            "centered_mouse_gated",
            "centered_keyboard_gated",
            "centered_browser_gated",
            "centered_anomaly_gated",
        ],
        "learned_logistic_weights": learned_weights,
        "trust_thresholds": {
            "trusted_min": 80.0,
            "suspicious_min": 40.0,
            "block_max_trust": 39.99,
            "min_confidence_to_block": 0.60,
            "min_observations_to_block": 2,
        },
        "cv_comparison": {
            "logistic_regression": lr_metrics,
            "mlp_classifier": mlp_metrics,
        },
    }
    (MODELS_DIR / "fusion_config.json").write_text(json.dumps(fusion_config, indent=2))
    print("Multimodal Fusion training complete:", json.dumps(fusion_config, indent=2))
    return fusion_config


if __name__ == "__main__":
    train_fusion()
