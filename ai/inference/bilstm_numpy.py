"""
Pure-NumPy + h5py Inference Engine for Keras Mouse BiLSTM (`ai/inference/bilstm_numpy.py`).

Loads the trained `mouse_bilstm.keras` archive (`config.json` + `model.weights.h5`)
directly without importing TensorFlow, shrinking serverless deployment size by >2 GB
while matching Keras inference numerically.
"""

import io
import json
import zipfile
from pathlib import Path
from typing import Optional, Tuple, Union

import h5py
import numpy as np


def _sigmoid(x: np.ndarray) -> np.ndarray:
    x_clipped = np.clip(x, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-x_clipped))


def _run_lstm(
    x: np.ndarray,
    kernel: np.ndarray,
    recurrent_kernel: np.ndarray,
    bias: np.ndarray,
    go_backwards: bool = False,
    return_sequences: bool = False,
) -> np.ndarray:
    batch_size, seq_len, _ = x.shape
    units = recurrent_kernel.shape[0]
    x_proj = x @ kernel + bias  # (B, T, 4*U)

    h = np.zeros((batch_size, units), dtype=np.float32)
    c = np.zeros((batch_size, units), dtype=np.float32)
    out_seq = np.empty((batch_size, seq_len, units), dtype=np.float32) if return_sequences else None

    steps = range(seq_len - 1, -1, -1) if go_backwards else range(seq_len)
    for t in steps:
        z = x_proj[:, t, :] + h @ recurrent_kernel
        i = _sigmoid(z[:, :units])
        f = _sigmoid(z[:, units : 2 * units])
        c_tilde = np.tanh(z[:, 2 * units : 3 * units])
        o = _sigmoid(z[:, 3 * units :])
        c = f * c + i * c_tilde
        h = o * np.tanh(c)
        if out_seq is not None:
            # Keras Bidirectional reverses backward_layer sequences so index t aligns with input t
            out_seq[:, t, :] = h

    return out_seq if out_seq is not None else h


class NumpyMouseBiLSTM:
    """Drop-in inference wrapper matching `tf.keras.Model.predict` and `.input_shape`."""

    def __init__(
        self,
        input_shape: Tuple[Optional[int], ...],
        bilstm1_fwd: Tuple[np.ndarray, np.ndarray, np.ndarray],
        bilstm1_bwd: Tuple[np.ndarray, np.ndarray, np.ndarray],
        bn_params: Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float],
        bilstm2_fwd: Tuple[np.ndarray, np.ndarray, np.ndarray],
        bilstm2_bwd: Tuple[np.ndarray, np.ndarray, np.ndarray],
        dense1: Tuple[np.ndarray, np.ndarray],
        dense2: Tuple[np.ndarray, np.ndarray],
    ) -> None:
        self.input_shape = input_shape
        self.bilstm1_fwd = bilstm1_fwd
        self.bilstm1_bwd = bilstm1_bwd
        self.bn_params = bn_params
        self.bilstm2_fwd = bilstm2_fwd
        self.bilstm2_bwd = bilstm2_bwd
        self.dense1 = dense1
        self.dense2 = dense2

    @classmethod
    def from_keras_file(cls, path: Union[str, Path]) -> "NumpyMouseBiLSTM":
        with zipfile.ZipFile(path, "r") as zf:
            cfg = json.loads(zf.read("config.json"))
            weights_bytes = zf.read("model.weights.h5")

        layers = cfg["config"]["layers"]
        batch_shape = layers[0]["config"]["batch_shape"]
        input_shape = tuple(batch_shape)

        bn_epsilon = 1e-3
        for layer in layers:
            if layer.get("class_name") == "BatchNormalization":
                bn_epsilon = float(layer["config"].get("epsilon", 1e-3))
                break

        with h5py.File(io.BytesIO(weights_bytes), "r") as f:
            def _lstm_vars(prefix: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
                return (
                    f[f"{prefix}/vars/0"][()].astype(np.float32),
                    f[f"{prefix}/vars/1"][()].astype(np.float32),
                    f[f"{prefix}/vars/2"][()].astype(np.float32),
                )

            bilstm1_fwd = _lstm_vars("layers/bidirectional/forward_layer/cell")
            bilstm1_bwd = _lstm_vars("layers/bidirectional/backward_layer/cell")
            bn_params = (
                f["layers/batch_normalization/vars/0"][()].astype(np.float32),
                f["layers/batch_normalization/vars/1"][()].astype(np.float32),
                f["layers/batch_normalization/vars/2"][()].astype(np.float32),
                f["layers/batch_normalization/vars/3"][()].astype(np.float32),
                bn_epsilon,
            )
            bilstm2_fwd = _lstm_vars("layers/bidirectional_1/forward_layer/cell")
            bilstm2_bwd = _lstm_vars("layers/bidirectional_1/backward_layer/cell")
            dense1 = (
                f["layers/dense/vars/0"][()].astype(np.float32),
                f["layers/dense/vars/1"][()].astype(np.float32),
            )
            dense2 = (
                f["layers/dense_1/vars/0"][()].astype(np.float32),
                f["layers/dense_1/vars/1"][()].astype(np.float32),
            )

        return cls(
            input_shape=input_shape,
            bilstm1_fwd=bilstm1_fwd,
            bilstm1_bwd=bilstm1_bwd,
            bn_params=bn_params,
            bilstm2_fwd=bilstm2_fwd,
            bilstm2_bwd=bilstm2_bwd,
            dense1=dense1,
            dense2=dense2,
        )

    def predict(self, x: np.ndarray, verbose: int = 0) -> np.ndarray:  # noqa: ARG002
        arr = np.asarray(x, dtype=np.float32)
        if arr.shape[0] == 0:
            return np.zeros((0, 1), dtype=np.float32)

        fwd1 = _run_lstm(arr, *self.bilstm1_fwd, go_backwards=False, return_sequences=True)
        bwd1 = _run_lstm(arr, *self.bilstm1_bwd, go_backwards=True, return_sequences=True)
        h1 = np.concatenate([fwd1, bwd1], axis=-1)

        gamma, beta, mean, var, eps = self.bn_params
        h_bn = gamma * (h1 - mean) / np.sqrt(var + eps) + beta

        fwd2 = _run_lstm(h_bn, *self.bilstm2_fwd, go_backwards=False, return_sequences=False)
        bwd2 = _run_lstm(h_bn, *self.bilstm2_bwd, go_backwards=True, return_sequences=False)
        h2 = np.concatenate([fwd2, bwd2], axis=-1)

        w1, b1 = self.dense1
        h_dense = np.maximum(0.0, h2 @ w1 + b1)

        w2, b2 = self.dense2
        return _sigmoid(h_dense @ w2 + b2).astype(np.float32)
