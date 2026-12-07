"""
Real-Time Multimodal AI Inference Engine (`ai/inference/predictor.py`).

Uses the exact same preprocessing, feature extraction, scalers, and trained models
from training to score live visitor sessions across Mouse, Keyboard, Browser,
and Session Anomaly modalities, then fuses them via the calibrated Multimodal Fusion
model while handling missing modalities safely.
"""

import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ai.feature_extraction.browser_features import extract_browser_features
from ai.feature_extraction.keyboard_features import (
    KEYBOARD_FEATURE_NAMES,
    extract_keyboard_features,
)
from ai.feature_extraction.mouse_features import (
    SEQUENCE_LENGTH,
    build_mouse_sliding_windows,
    extract_mouse_summary_features,
)
from ai.feature_extraction.session_features import extract_session_features
from core.model_manager import ModelManager, model_manager
from core.system_config import config
from training.preprocess_browser import BROWSER_SESSION_FEATURE_NAMES
from training.train_browser_model import isolation_anomaly_to_prob
from training.train_fusion_model import build_fusion_features


@dataclass
class PredictionResult:
    human_probability: float
    bot_probability: float
    suspicion_score: float
    trust_score: float
    confidence_level: float
    risk_category: str
    security_action: str
    detection_reason: str
    inference_time_ms: float
    modality_probabilities: Dict[str, Optional[float]]
    modalities_observed: Dict[str, bool]
    feature_summaries: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TraceGuardPredictor:
    """Stateless-per-call predictor operating on a session's accumulated sliding window."""

    def __init__(self, manager: Optional[ModelManager] = None):
        self.manager = manager or model_manager

    def ensure_ready(self) -> None:
        if not self.manager.loaded:
            ok = self.manager.load_all()
            if not ok:
                raise RuntimeError(f"AI models not loaded: {self.manager.errors}")

    def predict_session(
        self,
        events: Sequence[Dict[str, Any]],
        request_count: int = 0,
        previous_trust_scores: Sequence[float] = (),
        observation_count: int = 1,
    ) -> PredictionResult:
        self.ensure_ready()
        t_start = time.perf_counter()

        mouse_all = [e for e in events if str(e.get("modality", "")).lower() == "mouse"]
        mouse_moves = [
            e
            for e in mouse_all
            if str(e.get("event_type", "mousemove")).lower() in {"mousemove", "move"}
        ]
        kb_events = [e for e in events if str(e.get("modality", "")).lower() == "keyboard"]
        br_events = [e for e in events if str(e.get("modality", "")).lower() == "browser"]

        mouse_summary = extract_mouse_summary_features(mouse_moves if mouse_moves else mouse_all)
        kb_summary = extract_keyboard_features(kb_events)
        br_summary = extract_browser_features(br_events, mouse_all)
        sess_summary = extract_session_features(events, request_count=request_count)

        # 1. Mouse BiLSTM prediction (requires >= 12 move points to avoid spurious padding predictions)
        has_mouse = len(mouse_moves) >= 12
        p_mouse: Optional[float] = None
        if has_mouse:
            windows = build_mouse_sliding_windows(
                mouse_moves[-250:], seq_len=SEQUENCE_LENGTH, stride=10, min_active_points=12
            )
            if len(windows) > 0:
                scaler = self.manager.models["mouse_scaler"]
                n_feat = windows.shape[-1]
                scaled = scaler.transform(windows.reshape(-1, n_feat)).reshape(windows.shape)
                scaled = np.clip(scaled, -15.0, 15.0).astype(np.float32)
                probs = self.manager.models["mouse_bilstm"].predict(scaled, verbose=0).ravel()
                # Focus on recent sliding windows
                p_mouse = float(np.mean(probs[-5:]))
            else:
                has_mouse = False

        # 2. Keyboard Random Forest prediction (requires >= 6 keyboard timing events)
        has_keyboard = len(kb_events) >= 6 and (
            kb_summary["key_press_duration_mean"] > 0 or kb_summary["inter_key_interval_mean"] > 0
        )
        p_keyboard: Optional[float] = None
        if has_keyboard:
            kb_vec = np.asarray(
                [[kb_summary[name] for name in KEYBOARD_FEATURE_NAMES]], dtype=np.float32
            )
            kb_scaled = self.manager.models["keyboard_scaler"].transform(kb_vec)
            p_keyboard = float(self.manager.models["keyboard_model"].predict_proba(kb_scaled)[0, 1])

        # 3. Browser + Session RF & Isolation Forest (requires >= 16 combined events to avoid warm-up friction)
        has_browser = len(events) >= 16
        p_browser: Optional[float] = None
        p_anomaly: Optional[float] = None
        if has_browser:
            merged = {**br_summary, **sess_summary}
            br_vec = np.asarray(
                [[merged[name] for name in BROWSER_SESSION_FEATURE_NAMES]], dtype=np.float32
            )
            br_scaled = self.manager.models["browser_scaler"].transform(br_vec)
            p_browser = float(self.manager.models["browser_model"].predict_proba(br_scaled)[0, 1])
            p_anomaly = float(
                isolation_anomaly_to_prob(self.manager.models["session_anomaly_model"], br_scaled)[0]
            )

        # 4. Multimodal Fusion (handles missing modalities neutrally via centered gating)
        n_active_modalities = int(has_mouse) + int(has_keyboard) + int(has_browser)
        if n_active_modalities == 0:
            bot_prob = 0.25
            human_prob = 0.75
            confidence = 0.15
        else:
            fus_vec = build_fusion_features(
                p_mouse if p_mouse is not None else 0.5,
                p_keyboard if p_keyboard is not None else 0.5,
                p_browser if p_browser is not None else 0.5,
                p_anomaly if p_anomaly is not None else 0.5,
                1 if has_mouse else 0,
                1 if has_keyboard else 0,
                1 if has_browser else 0,
            ).reshape(1, -1)
            bot_prob = float(self.manager.models["fusion_model"].predict_proba(fus_vec)[0, 1])
            human_prob = float(1.0 - bot_prob)

            prob_margin = abs(2.0 * bot_prob - 1.0)
            modality_coverage = n_active_modalities / 3.0
            volume_factor = min(1.0, len(events) / 60.0)
            confidence = float(
                np.clip(0.55 * prob_margin + 0.30 * modality_coverage + 0.15 * volume_factor, 0.05, 0.99)
            )

        # Instantaneous trust score from fused human probability + sliding window smoothing
        instant_trust = float(np.clip(human_prob * 100.0, 0.0, 100.0))
        if previous_trust_scores:
            recent = list(previous_trust_scores[-4:]) + [instant_trust]
            # Weighted toward recent observations without single-spike overreaction
            trust_score = float(np.clip(0.45 * instant_trust + 0.55 * np.mean(recent[:-1]), 0.0, 100.0))
        else:
            trust_score = instant_trust

        suspicion_score = float(np.clip(100.0 - trust_score, 0.0, 100.0))
        th = config.thresholds

        if trust_score >= th.trusted_min:
            risk_category = "TRUSTED_HUMAN"
            security_action = "ALLOW"
        elif trust_score >= th.suspicious_min:
            risk_category = "SUSPICIOUS_ACTIVITY"
            security_action = "CHALLENGE" if confidence >= 0.45 else "MONITOR"
        else:
            risk_category = "HIGH_RISK"
            # Protect genuine users: only hard-block when bot probability, confidence & observations are all sufficient
            if (
                bot_prob >= 0.65
                and confidence >= th.min_confidence_to_block
                and observation_count >= th.min_observations_to_block
            ):
                security_action = "BLOCK"
            else:
                security_action = "CHALLENGE"

        reasons: List[str] = []
        if p_mouse is not None and p_mouse >= 0.65:
            reasons.append(f"Automated mouse trajectory pattern (p={p_mouse:.2f})")
        if p_keyboard is not None and p_keyboard >= 0.65:
            reasons.append(f"Mechanical keystroke timing (p={p_keyboard:.2f})")
        if p_browser is not None and p_browser >= 0.65:
            reasons.append(f"Anomalous browser interaction cadence (p={p_browser:.2f})")
        if p_anomaly is not None and p_anomaly >= 0.70:
            reasons.append(f"Session outlier score ({p_anomaly:.2f})")
        if not reasons:
            if n_active_modalities == 0:
                reasons.append("Initial session warm-up (insufficient behavioural events)")
            else:
                reasons.append("Natural human multimodal dynamics observed")

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0

        return PredictionResult(
            human_probability=round(human_prob, 4),
            bot_probability=round(bot_prob, 4),
            suspicion_score=round(suspicion_score, 2),
            trust_score=round(trust_score, 2),
            confidence_level=round(confidence, 4),
            risk_category=risk_category,
            security_action=security_action,
            detection_reason="; ".join(reasons),
            inference_time_ms=round(elapsed_ms, 3),
            modality_probabilities={
                "mouse": round(p_mouse, 4) if p_mouse is not None else None,
                "keyboard": round(p_keyboard, 4) if p_keyboard is not None else None,
                "browser": round(p_browser, 4) if p_browser is not None else None,
                "session_anomaly": round(p_anomaly, 4) if p_anomaly is not None else None,
            },
            modalities_observed={
                "mouse": has_mouse,
                "keyboard": has_keyboard,
                "browser": has_browser,
            },
            feature_summaries={
                "mouse": mouse_summary,
                "keyboard": kb_summary,
                "browser": br_summary,
                "session": sess_summary,
            },
        )


predictor = TraceGuardPredictor()
