"""
Train Model 1: Mouse Behaviour Detection (Bidirectional LSTM).

Architecture:
  Input(50, 7) -> BiLSTM(64, return_sequences=True) -> Dropout(0.3)
  -> BatchNormalization -> BiLSTM(32) -> Dropout(0.3) -> Dense(32, relu) -> Dense(1, sigmoid)
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.utils.class_weight import compute_class_weight

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
MODELS_DIR = ROOT_DIR / "trained_models"
PLOTS_DIR = ROOT_DIR / "documentation" / "plots"


def build_mouse_bilstm(seq_len: int = 50, n_features: int = 7) -> tf.keras.Model:
    inputs = tf.keras.Input(shape=(seq_len, n_features), name="mouse_sequence")
    x = tf.keras.layers.Bidirectional(
        tf.keras.layers.LSTM(64, return_sequences=True), name="bilstm_64"
    )(inputs)
    x = tf.keras.layers.Dropout(0.3, name="dropout_1")(x)
    x = tf.keras.layers.BatchNormalization(name="batch_norm")(x)
    x = tf.keras.layers.Bidirectional(
        tf.keras.layers.LSTM(32, return_sequences=False), name="bilstm_32"
    )(x)
    x = tf.keras.layers.Dropout(0.3, name="dropout_2")(x)
    x = tf.keras.layers.Dense(32, activation="relu", name="dense_hidden")(x)
    outputs = tf.keras.layers.Dense(1, activation="sigmoid", name="bot_probability")(x)

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="TraceGuard_Mouse_BiLSTM")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="binary_crossentropy",
        metrics=[
            "accuracy",
            tf.keras.metrics.AUC(name="auc"),
        ],
    )
    return model


def train_mouse_model(epochs: int = 35, batch_size: int = 32) -> dict:
    tf.keras.utils.set_random_seed(42)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    data = np.load(PROCESSED_DIR / "mouse_windows.npz", allow_pickle=True)
    X_train, y_train = data["X_train"], data["y_train"]
    X_val, y_val = data["X_val"], data["y_val"]

    classes = np.unique(y_train)
    weights = compute_class_weight(class_weight="balanced", classes=classes, y=y_train)
    class_weight = {int(c): float(w) for c, w in zip(classes, weights)}

    model = build_mouse_bilstm(seq_len=X_train.shape[1], n_features=X_train.shape[2])
    ckpt_path = MODELS_DIR / "mouse_bilstm.keras"

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_auc", mode="max", patience=8, restore_best_weights=True
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=4, min_lr=1e-5
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(ckpt_path),
            monitor="val_auc",
            mode="max",
            save_best_only=True,
        ),
    ]

    history = model.fit(
        X_train,
        y_train,
        validation_data=(X_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=2,
    )

    # Ensure best checkpoint is saved
    model.save(ckpt_path)

    # Save training accuracy and loss plots
    hist = history.history
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(hist["accuracy"], label="Train Accuracy", color="#22d3ee")
    axes[0].plot(hist["val_accuracy"], label="Val Accuracy", color="#3b82f6")
    axes[0].set_title("Mouse BiLSTM Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].legend()
    axes[0].grid(alpha=0.25)

    axes[1].plot(hist["loss"], label="Train Loss", color="#f97316")
    axes[1].plot(hist["val_loss"], label="Val Loss", color="#ef4444")
    axes[1].set_title("Mouse BiLSTM Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Binary Cross-Entropy")
    axes[1].legend()
    axes[1].grid(alpha=0.25)

    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "mouse_training_history.png", dpi=150)
    plt.close(fig)

    summary = {
        "model_path": str(ckpt_path),
        "epochs_ran": len(hist["loss"]),
        "best_val_accuracy": float(max(hist["val_accuracy"])),
        "best_val_auc": float(max(hist["val_auc"])),
        "final_train_loss": float(hist["loss"][-1]),
    }
    (MODELS_DIR / "mouse_training_history.json").write_text(json.dumps(hist, indent=2))
    print("Mouse BiLSTM training complete:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    train_mouse_model()
