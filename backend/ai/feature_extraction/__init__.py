"""Feature extraction modules for TRACEGUARD behavioural modalities."""

from ai.feature_extraction.mouse_features import (
    MOUSE_SEQUENCE_FEATURES,
    SEQUENCE_LENGTH,
    compute_fractional_derivative_05,
    extract_mouse_sequence_features,
    extract_mouse_summary_features,
    build_mouse_sliding_windows,
)
from ai.feature_extraction.keyboard_features import (
    KEYBOARD_FEATURE_NAMES,
    extract_keyboard_features,
)
from ai.feature_extraction.browser_features import (
    BROWSER_FEATURE_NAMES,
    extract_browser_features,
)
from ai.feature_extraction.session_features import (
    SESSION_FEATURE_NAMES,
    extract_session_features,
)

__all__ = [
    "MOUSE_SEQUENCE_FEATURES",
    "SEQUENCE_LENGTH",
    "compute_fractional_derivative_05",
    "extract_mouse_sequence_features",
    "extract_mouse_summary_features",
    "build_mouse_sliding_windows",
    "KEYBOARD_FEATURE_NAMES",
    "extract_keyboard_features",
    "BROWSER_FEATURE_NAMES",
    "extract_browser_features",
    "SESSION_FEATURE_NAMES",
    "extract_session_features",
]
