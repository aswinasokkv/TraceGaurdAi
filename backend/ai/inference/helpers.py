"""
Lightweight Runtime Inference Helpers (`ai/inference/helpers.py`).

Shared constants and stateless math helpers used by both training pipelines and
real-time serverless inference without pulling training dependencies (pandas,
matplotlib, tensorflow) into the API runtime.
"""

from typing import Any
import numpy as np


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


def isolation_anomaly_to_prob(iso_model: Any, X: np.ndarray) -> np.ndarray:
    """
    Convert IsolationForest decision_function (higher = more normal/human)
    to a continuous [0, 1] anomaly score (higher = more anomalous).
    """
    raw_scores = iso_model.decision_function(X)
    return 1.0 / (1.0 + np.exp(4.0 * raw_scores))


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
