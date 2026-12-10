"""
Mouse Movement Feature Extraction Module (`mouse_features.py`).

Extracts sequential kinematic features (50 x 7) for the Bidirectional LSTM
as well as summary kinematic/neuromotor metrics for diagnostics & dashboarding.
All calculations derive solely from (x, y, timestamp) coordinates so training
and live browser inference share the exact same mathematical pipeline.
"""

from typing import Any, Dict, List, Sequence, Tuple
import numpy as np


SEQUENCE_LENGTH = 50

MOUSE_SEQUENCE_FEATURES = [
    "delta_x",
    "delta_y",
    "dt_ms",
    "velocity",
    "acceleration",
    "curvature",
    "frac_deriv_05",
]


def _grunwald_letnikov_weights(alpha: float = 0.5, order_memory: int = 16) -> np.ndarray:
    """Compute Grünwald-Letnikov fractional binomial coefficients w_j^(alpha)."""
    weights = np.zeros(order_memory, dtype=np.float64)
    weights[0] = 1.0
    for j in range(1, order_memory):
        weights[j] = weights[j - 1] * (1.0 - (alpha + 1.0) / float(j))
    return weights


_GL_WEIGHTS_05 = _grunwald_letnikov_weights(alpha=0.5, order_memory=16)


def compute_fractional_derivative_05(
    signal: np.ndarray,
    dt_seconds: np.ndarray,
    alpha: float = 0.5,
) -> np.ndarray:
    """
    Compute the 0.5-order Grünwald-Letnikov fractional derivative of a 1D signal.

    For non-uniform browser sampling, dt_seconds is stabilized to [0.005s, 0.25s]
    to prevent division-by-zero spikes on duplicate timestamps or pause gaps.
    Captures neuromotor memory and micro-tremor characteristic of human movement.
    """
    n = len(signal)
    if n == 0:
        return np.zeros(0, dtype=np.float64)

    weights = _GL_WEIGHTS_05 if alpha == 0.5 else _grunwald_letnikov_weights(alpha, 16)
    mem = len(weights)
    safe_dt = np.clip(dt_seconds, 0.005, 0.25)
    denom = np.power(safe_dt, alpha)

    out = np.zeros(n, dtype=np.float64)
    for k in range(n):
        max_j = min(k + 1, mem)
        # Dot product of GL weights with reversed recent history slice
        hist = signal[k - max_j + 1 : k + 1][::-1]
        out[k] = float(np.dot(weights[:max_j], hist)) / denom[k]
    return out


def _normalize_events(events: Sequence[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extract sorted (x, y, t_ms) arrays from raw mouse event dictionaries."""
    pts: List[Tuple[float, float, float]] = []
    for ev in events:
        x = ev.get("x_position", ev.get("x"))
        y = ev.get("y_position", ev.get("y"))
        t = ev.get("timestamp", ev.get("t"))
        if x is None or y is None or t is None:
            continue
        try:
            xf, yf, tf = float(x), float(y), float(t)
        except (TypeError, ValueError):
            continue
        if np.isfinite(xf) and np.isfinite(yf) and np.isfinite(tf):
            pts.append((xf, yf, tf))

    if not pts:
        return np.empty(0), np.empty(0), np.empty(0)

    # Preserve order for equal timestamps, sort monotonic in time
    pts.sort(key=lambda item: item[2])
    arr = np.asarray(pts, dtype=np.float64)
    return arr[:, 0], arr[:, 1], arr[:, 2]


def extract_mouse_sequence_features(events: Sequence[Dict[str, Any]]) -> np.ndarray:
    """
    Convert a stream of mouse events into a dense (N, 7) kinematic matrix.

    Features per step:
      0. delta_x       - horizontal displacement (px, clipped [-500, 500])
      1. delta_y       - vertical displacement (px, clipped [-500, 500])
      2. dt_ms         - elapsed time since previous event (ms, clipped [1, 1000])
      3. velocity      - instantaneous speed log1p(px/s)
      4. acceleration  - signed log1p(|dv/dt|)
      5. curvature     - turning angle magnitude |d(theta)| in radians [0, pi]
      6. frac_deriv_05 - signed log1p of 0.5-order fractional derivative magnitude
    """
    x, y, t = _normalize_events(events)
    n = len(x)
    if n < 2:
        return np.zeros((0, len(MOUSE_SEQUENCE_FEATURES)), dtype=np.float32)

    dx = np.diff(x, prepend=x[0])
    dy = np.diff(y, prepend=y[0])
    dt_raw = np.diff(t, prepend=t[0])

    # Handle duplicate or zero timestamps cleanly without inflating velocity
    dt_ms = np.where(dt_raw <= 0.0, 16.0, dt_raw)
    dt_ms = np.clip(dt_ms, 1.0, 1000.0)
    dt_s = dt_ms / 1000.0

    dx_c = np.clip(dx, -500.0, 500.0)
    dy_c = np.clip(dy, -500.0, 500.0)
    dist = np.hypot(dx_c, dy_c)

    # Instantaneous speed (px/s)
    speed = np.where(dt_raw > 0.0, dist / dt_s, 0.0)
    speed = np.clip(speed, 0.0, 25000.0)

    # Acceleration (px/s^2)
    dv = np.diff(speed, prepend=speed[0])
    accel = np.clip(dv / dt_s, -500000.0, 500000.0)

    # Direction & turning curvature
    angles = np.arctan2(dy_c, dx_c)
    d_angle = np.diff(angles, prepend=angles[0])
    # Wrap to [-pi, pi]
    d_angle = (d_angle + np.pi) % (2.0 * np.pi) - np.pi
    curvature = np.where(dist > 0.5, np.abs(d_angle), 0.0)

    # 0.5-order fractional derivatives on x(t) and y(t)
    fdx = compute_fractional_derivative_05(dx_c, dt_s, alpha=0.5)
    fdy = compute_fractional_derivative_05(dy_c, dt_s, alpha=0.5)
    frac_mag = np.hypot(fdx, fdy)

    # Log-compress heavy-tailed kinematic magnitudes for neural network stability
    vel_feat = np.log1p(speed)
    acc_feat = np.sign(accel) * np.log1p(np.abs(accel))
    frac_feat = np.log1p(np.clip(frac_mag, 0.0, 50000.0))

    mat = np.column_stack(
        [dx_c, dy_c, dt_ms, vel_feat, acc_feat, curvature, frac_feat]
    ).astype(np.float32)
    return mat


def build_mouse_sliding_windows(
    events: Sequence[Dict[str, Any]],
    seq_len: int = SEQUENCE_LENGTH,
    stride: int = 10,
    min_active_points: int = 12,
) -> np.ndarray:
    """
    Slice sequential mouse features into overlapping (num_windows, seq_len, 7) tensors.

    If fewer than `seq_len` points are available (but >= `min_active_points`),
    left-pads with zeros so short live sessions can still be evaluated safely.
    """
    seq = extract_mouse_sequence_features(events)
    n = len(seq)
    if n < min_active_points:
        return np.zeros((0, seq_len, len(MOUSE_SEQUENCE_FEATURES)), dtype=np.float32)

    if n < seq_len:
        pad = np.zeros((seq_len - n, seq.shape[1]), dtype=np.float32)
        return np.expand_dims(np.vstack([pad, seq]), axis=0)

    windows = []
    for start in range(0, n - seq_len + 1, stride):
        win = seq[start : start + seq_len]
        # Skip completely motionless windows
        if np.sum(np.abs(win[:, 0]) + np.abs(win[:, 1])) > 1.0:
            windows.append(win)

    if not windows:
        windows.append(seq[-seq_len:])
    return np.asarray(windows, dtype=np.float32)


def extract_mouse_summary_features(events: Sequence[Dict[str, Any]]) -> Dict[str, float]:
    """
    Compute interpretable mouse summary features for analytics & session inspection:
    position stats, velocity, acceleration, jerk, curvature, direction changes,
    movement distance/duration/pauses, 0.5-order fractional derivative std,
    and movement irregularity.
    """
    x, y, t = _normalize_events(events)
    if len(x) < 3:
        return {
            "point_count": float(len(x)),
            "movement_distance": 0.0,
            "movement_duration_ms": 0.0,
            "movement_pauses": 0.0,
            "velocity_mean": 0.0,
            "velocity_std": 0.0,
            "acceleration_mean": 0.0,
            "jerk_mean": 0.0,
            "curvature_mean": 0.0,
            "direction_changes": 0.0,
            "frac_deriv_05_mean": 0.0,
            "frac_deriv_05_std": 0.0,
            "movement_irregularity": 0.0,
            "straightness_ratio": 1.0,
        }

    dx = np.diff(x)
    dy = np.diff(y)
    dt_raw = np.diff(t)
    dt_ms = np.clip(np.where(dt_raw <= 0.0, 16.0, dt_raw), 1.0, 2000.0)
    dt_s = dt_ms / 1000.0

    step_dist = np.hypot(dx, dy)
    total_dist = float(np.sum(step_dist))
    total_dur = float(max(0.0, t[-1] - t[0]))
    pauses = int(np.sum(dt_raw >= 250.0))

    speed = np.clip(step_dist / dt_s, 0.0, 25000.0)
    accel = np.diff(speed, prepend=speed[0]) / dt_s
    jerk = np.diff(accel, prepend=accel[0]) / dt_s

    angles = np.arctan2(dy, dx)
    d_angle = (np.diff(angles, prepend=angles[0]) + np.pi) % (2.0 * np.pi) - np.pi
    moving_mask = step_dist > 0.5
    curvature = np.abs(d_angle[moving_mask]) if np.any(moving_mask) else np.zeros(1)
    direction_changes = int(np.sum(np.abs(d_angle[moving_mask]) > (np.pi / 6.0))) if np.any(moving_mask) else 0

    fdx = compute_fractional_derivative_05(dx, dt_s, alpha=0.5)
    fdy = compute_fractional_derivative_05(dy, dt_s, alpha=0.5)
    f_mag = np.hypot(fdx, fdy)

    net_disp = float(np.hypot(x[-1] - x[0], y[-1] - y[0]))
    straightness = float(net_disp / max(total_dist, 1e-6)) if total_dist > 0 else 1.0
    speed_cv = float(np.std(speed) / max(np.mean(speed), 1e-6))
    irregularity = float(np.std(curvature) + 0.5 * speed_cv)

    return {
        "point_count": float(len(x)),
        "movement_distance": total_dist,
        "movement_duration_ms": total_dur,
        "movement_pauses": float(pauses),
        "velocity_mean": float(np.mean(speed)),
        "velocity_std": float(np.std(speed)),
        "acceleration_mean": float(np.mean(np.abs(accel))),
        "jerk_mean": float(np.mean(np.abs(jerk))),
        "curvature_mean": float(np.mean(curvature)),
        "direction_changes": float(direction_changes),
        "frac_deriv_05_mean": float(np.mean(f_mag)),
        "frac_deriv_05_std": float(np.std(f_mag)),
        "movement_irregularity": irregularity,
        "straightness_ratio": float(np.clip(straightness, 0.0, 1.0)),
    }
