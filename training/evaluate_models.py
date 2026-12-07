"""
Comprehensive Model Evaluation & Report Generation (`evaluate_models.py`).

Evaluates all trained models strictly on the held-out Test sessions (`6` unseen
sessions in `traceguard_all_raw_all.csv`) plus auxiliary human false-positive
benchmarks (Balabit Mouse Dynamics & CMU Keystroke).

Computes Accuracy, Precision, Recall, F1-score, Confusion Matrix, ROC-AUC,
FPR, FNR, and Inference Latency, and generates plots + `MODEL_REPORT.md`.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.feature_extraction.browser_features import BROWSER_FEATURE_NAMES
from ai.feature_extraction.keyboard_features import KEYBOARD_FEATURE_NAMES
from training.preprocess_browser import BROWSER_SESSION_FEATURE_NAMES
from training.train_browser_model import isolation_anomaly_to_prob
from training.train_fusion_model import build_fusion_features

PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"
PLOTS_DIR = ROOT_DIR / "documentation" / "plots"


def _compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    fpr = float(fp / max(fp + tn, 1))
    fnr = float(fn / max(fn + tp, 1))
    auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": auc,
        "fpr": fpr,
        "fnr": fnr,
        "confusion_matrix": cm.tolist(),
        "support": {"human": int((y_true == 0).sum()), "bot": int((y_true == 1).sum())},
    }


def evaluate_all() -> Dict:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load models
    mouse_model = tf.keras.models.load_model(MODELS_DIR / "mouse_bilstm.keras")
    kb_model = joblib.load(MODELS_DIR / "keyboard_model.pkl")
    br_model = joblib.load(MODELS_DIR / "browser_model.pkl")
    iso_model = joblib.load(MODELS_DIR / "session_anomaly_model.pkl")
    fusion_model = joblib.load(MODELS_DIR / "fusion_model.pkl")

    # Load held-out test splits
    m_data = np.load(PROCESSED_DIR / "mouse_windows.npz", allow_pickle=True)
    k_data = np.load(PROCESSED_DIR / "keyboard_windows.npz", allow_pickle=True)
    b_data = np.load(PROCESSED_DIR / "browser_windows.npz", allow_pickle=True)

    X_m_test, y_m_test, s_m_test = m_data["X_test"], m_data["y_test"], m_data["sid_test"]
    X_k_test, y_k_test, s_k_test = k_data["X_test"], k_data["y_test"], k_data["sid_test"]
    X_b_test, y_b_test, s_b_test = b_data["X_test"], b_data["y_test"], b_data["sid_test"]

    # Warm-up TF once for realistic latency timing
    _ = mouse_model.predict(X_m_test[:1], verbose=0)

    # 1. Mouse BiLSTM Evaluation + Latency
    t0 = time.perf_counter()
    p_m_test = mouse_model.predict(X_m_test, verbose=0).ravel()
    m_latency_ms = ((time.perf_counter() - t0) * 1000.0) / max(len(X_m_test), 1)
    mouse_metrics = _compute_metrics(y_m_test, p_m_test)
    mouse_metrics["inference_ms_per_window"] = float(m_latency_ms)

    # 2. Keyboard RF Evaluation + Latency
    t0 = time.perf_counter()
    p_k_test = kb_model.predict_proba(X_k_test)[:, 1]
    k_latency_ms = ((time.perf_counter() - t0) * 1000.0) / max(len(X_k_test), 1)
    kb_metrics = _compute_metrics(y_k_test, p_k_test)
    kb_metrics["inference_ms_per_window"] = float(k_latency_ms)

    # Optional Keyboard BiLSTM comparison if saved
    kb_bilstm_metrics = {}
    kb_seq_path = MODELS_DIR / "keyboard_bilstm_exp.keras"
    if kb_seq_path.exists():
        from training.train_keyboard_model import _build_sequential_keyboard_data
        seq_data = _build_sequential_keyboard_data()
        X_sq_te, y_sq_te = seq_data["test"]
        seq_scaler = joblib.load(MODELS_DIR / "keyboard_seq_scaler.pkl")
        X_sq_te_s = seq_scaler.transform(X_sq_te.reshape(-1, 2)).reshape(X_sq_te.shape)
        kb_lstm = tf.keras.models.load_model(kb_seq_path)
        p_kb_lstm = kb_lstm.predict(X_sq_te_s, verbose=0).ravel()
        kb_bilstm_metrics = _compute_metrics(y_sq_te, p_kb_lstm)

    # 3. Browser RF & Isolation Forest Evaluation + Latency
    t0 = time.perf_counter()
    p_b_test = br_model.predict_proba(X_b_test)[:, 1]
    b_latency_ms = ((time.perf_counter() - t0) * 1000.0) / max(len(X_b_test), 1)
    browser_rf_metrics = _compute_metrics(y_b_test, p_b_test)
    browser_rf_metrics["inference_ms_per_window"] = float(b_latency_ms)

    p_iso_test = isolation_anomaly_to_prob(iso_model, X_b_test)
    iso_metrics = _compute_metrics(y_b_test, p_iso_test)

    # 4. Multimodal Fusion Evaluation on Held-Out Test Sessions
    test_sids = sorted(set(s_m_test.tolist()) & set(s_k_test.tolist()) & set(s_b_test.tolist()))
    fusion_y = []
    fusion_p = []
    fusion_p_mouse_only = []
    session_breakdown = []

    t0 = time.perf_counter()
    for sid in test_sids:
        lbl = int(y_m_test[s_m_test == sid][0])
        mp_chunks = np.array_split(p_m_test[s_m_test == sid], 4)
        kp_chunks = np.array_split(p_k_test[s_k_test == sid], 4)
        bp_chunks = np.array_split(p_b_test[s_b_test == sid], 4)
        ap_chunks = np.array_split(p_iso_test[s_b_test == sid], 4)

        sess_probs = []
        for i in range(4):
            vec = build_fusion_features(
                float(np.mean(mp_chunks[i])),
                float(np.mean(kp_chunks[i])),
                float(np.mean(bp_chunks[i])),
                float(np.mean(ap_chunks[i])),
                1,
                1,
                1,
            ).reshape(1, -1)
            prob = float(fusion_model.predict_proba(vec)[0, 1])
            fusion_y.append(lbl)
            fusion_p.append(prob)
            sess_probs.append(prob)

            vec_mo = build_fusion_features(float(np.mean(mp_chunks[i])), 0.5, 0.5, 0.5, 1, 0, 0).reshape(1, -1)
            fusion_p_mouse_only.append(float(fusion_model.predict_proba(vec_mo)[0, 1]))

        session_breakdown.append(
            {
                "session_id": sid,
                "true_label": "BOT" if lbl == 1 else "HUMAN",
                "mean_bot_probability": float(np.mean(sess_probs)),
                "mean_mouse_prob": float(np.mean(p_m_test[s_m_test == sid])),
                "mean_keyboard_prob": float(np.mean(p_k_test[s_k_test == sid])),
                "mean_browser_prob": float(np.mean(p_b_test[s_b_test == sid])),
            }
        )

    fus_latency_ms = ((time.perf_counter() - t0) * 1000.0) / max(len(fusion_y), 1)
    fusion_y_arr = np.asarray(fusion_y)
    fusion_p_arr = np.asarray(fusion_p)
    fusion_metrics = _compute_metrics(fusion_y_arr, fusion_p_arr)
    fusion_metrics["inference_ms_per_slice"] = float(fus_latency_ms)

    fusion_mouse_only_metrics = _compute_metrics(fusion_y_arr, np.asarray(fusion_p_mouse_only))

    # 5. Auxiliary Human False-Positive Checks (Balabit RDP & CMU Keystroke)
    aux_results = {}
    bal_path = PROCESSED_DIR / "balabit_human_eval.npz"
    if bal_path.exists():
        bal = np.load(bal_path, allow_pickle=True)
        if len(bal["X"]) > 0:
            bal_probs = mouse_model.predict(bal["X"], verbose=0).ravel()
            aux_results["balabit_rdp_human_benchmark"] = {
                "windows_evaluated": int(len(bal_probs)),
                "mean_bot_probability": float(np.mean(bal_probs)),
                "human_pass_rate_at_0.5": float(np.mean(bal_probs < 0.5)),
                "note": "9 Hz RDP administrative sessions vs 60 Hz browser training distribution",
            }

    cmu_path = PROCESSED_DIR / "cmu_human_eval.npz"
    if cmu_path.exists():
        cmu = np.load(cmu_path, allow_pickle=True)
        if len(cmu["X"]) > 0:
            cmu_probs = kb_model.predict_proba(cmu["X"])[:, 1]
            aux_results["cmu_keystroke_human_benchmark"] = {
                "windows_evaluated": int(len(cmu_probs)),
                "mean_bot_probability": float(np.mean(cmu_probs)),
                "human_pass_rate_at_0.5": float(np.mean(cmu_probs < 0.5)),
                "note": "Fixed password '.tie5Roanl' (11 chars) typed by 51 human subjects",
            }

    # --- Generate Plots ---
    # 1. Confusion Matrices
    fig, axes = plt.subplots(2, 2, figsize=(11, 9))
    cm_items = [
        ("Mouse BiLSTM (Test)", mouse_metrics["confusion_matrix"]),
        ("Keyboard RF (Test)", kb_metrics["confusion_matrix"]),
        ("Browser+Session RF (Test)", browser_rf_metrics["confusion_matrix"]),
        ("Multimodal Fusion (Test)", fusion_metrics["confusion_matrix"]),
    ]
    for ax, (title, cm) in zip(axes.ravel(), cm_items):
        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
            cbar=False,
            xticklabels=["HUMAN", "BOT"],
            yticklabels=["HUMAN", "BOT"],
            ax=ax,
        )
        ax.set_title(title)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "confusion_matrices.png", dpi=150)
    plt.close(fig)

    # 2. ROC Curves
    fig, ax = plt.subplots(figsize=(7.5, 6))
    roc_items = [
        ("Mouse BiLSTM", y_m_test, p_m_test, "#22d3ee"),
        ("Keyboard RF", y_k_test, p_k_test, "#3b82f6"),
        ("Browser+Session RF", y_b_test, p_b_test, "#a855f7"),
        ("Session IsolationForest", y_b_test, p_iso_test, "#f59e0b"),
        ("Multimodal Fusion", fusion_y_arr, fusion_p_arr, "#10b981"),
    ]
    for name, yt, yp, col in roc_items:
        if len(np.unique(yt)) > 1:
            fpr, tpr, _ = roc_curve(yt, yp)
            auc_val = roc_auc_score(yt, yp)
            ax.plot(fpr, tpr, label=f"{name} (AUC = {auc_val:.3f})", color=col, linewidth=2)
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
    ax.set_title("TRACEGUARD Test ROC Curves (Session-Separated Holdout)")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "roc_curves.png", dpi=150)
    plt.close(fig)

    # 3. Feature Importance Graphs (Keyboard RF & Browser RF)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    kb_imp = pd.Series(kb_model.feature_importances_, index=KEYBOARD_FEATURE_NAMES).sort_values()
    kb_imp.tail(10).plot(kind="barh", ax=axes[0], color="#3b82f6")
    axes[0].set_title("Top Keyboard RF Feature Importances")
    axes[0].set_xlabel("Gini Importance")

    br_imp = pd.Series(br_model.feature_importances_, index=BROWSER_SESSION_FEATURE_NAMES).sort_values()
    br_imp.tail(10).plot(kind="barh", ax=axes[1], color="#22d3ee")
    axes[1].set_title("Top Browser+Session RF Feature Importances")
    axes[1].set_xlabel("Gini Importance")

    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "feature_importance.png", dpi=150)
    plt.close(fig)

    full_report = {
        "evaluation_scope": "Strictly held-out test sessions (never seen in training, scaling, or fusion CV)",
        "test_sessions": test_sids,
        "models": {
            "mouse_bilstm": mouse_metrics,
            "keyboard_rf": kb_metrics,
            "keyboard_bilstm_exp": kb_bilstm_metrics,
            "browser_rf": browser_rf_metrics,
            "session_isolation_forest": iso_metrics,
            "multimodal_fusion": fusion_metrics,
            "multimodal_fusion_mouse_only": fusion_mouse_only_metrics,
        },
        "session_breakdown": session_breakdown,
        "auxiliary_human_benchmarks": aux_results,
    }
    (MODELS_DIR / "evaluation_metrics.json").write_text(json.dumps(full_report, indent=2))
    _write_model_report_md(full_report)
    print("Evaluation complete! Metrics saved to trained_models/evaluation_metrics.json and MODEL_REPORT.md")
    return full_report


def _write_model_report_md(report: Dict) -> None:
    m = report["models"]
    lines = [
        "# TRACEGUARD Model Training & Evaluation Report",
        "",
        "All metrics below were measured strictly on **held-out test sessions** (`"
        + ", ".join(report["test_sessions"])
        + "`) that were excluded from feature scaling, base-model training, and out-of-fold fusion calibration.",
        "",
        "## 1. Model Comparison (Held-Out Test Set)",
        "",
        "| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC | FPR | FNR | Latency (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    rows = [
        ("Mouse BiLSTM (50x7)", m["mouse_bilstm"], m["mouse_bilstm"].get("inference_ms_per_window", 0.0)),
        ("Keyboard Random Forest", m["keyboard_rf"], m["keyboard_rf"].get("inference_ms_per_window", 0.0)),
        ("Browser+Session Random Forest", m["browser_rf"], m["browser_rf"].get("inference_ms_per_window", 0.0)),
        ("Session Isolation Forest", m["session_isolation_forest"], 0.0),
        ("Multimodal Fusion (All Modalities)", m["multimodal_fusion"], m["multimodal_fusion"].get("inference_ms_per_slice", 0.0)),
        ("Multimodal Fusion (Mouse Only)", m["multimodal_fusion_mouse_only"], 0.0),
    ]
    if m.get("keyboard_bilstm_exp"):
        rows.insert(2, ("Keyboard BiLSTM (Experimental)", m["keyboard_bilstm_exp"], 0.0))

    for name, met, lat in rows:
        lines.append(
            f"| {name} | {met['accuracy']:.4f} | {met['precision']:.4f} | {met['recall']:.4f} | "
            f"{met['f1_score']:.4f} | {met['roc_auc']:.4f} | {met['fpr']:.4f} | {met['fnr']:.4f} | {lat:.3f} |"
        )

    lines.extend([
        "",
        "## 2. Per-Session Held-Out Test Predictions",
        "",
        "| Session ID | True Label | Mouse Prob | Keyboard Prob | Browser Prob | Fused Bot Prob |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for s in report["session_breakdown"]:
        lines.append(
            f"| {s['session_id']} | {s['true_label']} | {s['mean_mouse_prob']:.4f} | "
            f"{s['mean_keyboard_prob']:.4f} | {s['mean_browser_prob']:.4f} | {s['mean_bot_probability']:.4f} |"
        )

    lines.extend([
        "",
        "## 3. Auxiliary Human Benchmarks (Zero Bot Mixing)",
        "",
    ])
    for name, info in report.get("auxiliary_human_benchmarks", {}).items():
        lines.append(
            f"- **{name}**: evaluated `{info['windows_evaluated']}` human windows; "
            f"mean bot probability = `{info['mean_bot_probability']:.4f}`, "
            f"human pass rate (<0.5) = `{info['human_pass_rate_at_0.5']:.4f}` ({info['note']})."
        )

    lines.extend([
        "",
        "## 4. Generated Evaluation Plots",
        "",
        "- `documentation/plots/mouse_training_history.png`",
        "- `documentation/plots/confusion_matrices.png`",
        "- `documentation/plots/roc_curves.png`",
        "- `documentation/plots/feature_importance.png`",
    ])
    (ROOT_DIR / "MODEL_REPORT.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    evaluate_all()
