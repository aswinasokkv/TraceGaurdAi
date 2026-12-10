"""
Model Manager (`core/model_manager.py`).

Loads all trained AI models, scalers, and configurations; verifies artifact
availability and schema compatibility; exposes loaded models to the inference engine
and TRACEGUARD_CORE CLI.

In lightweight/serverless runtimes (without TensorFlow or local `trained_models/`),
loads `mouse_bilstm.keras` via pure-NumPy + h5py and fetches missing artifacts from
Supabase Storage (`config.supabase_models_url`) into `/tmp/trained_models`.
"""

import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Optional

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib

from ai.inference.bilstm_numpy import NumpyMouseBiLSTM
from core.system_config import config


REQUIRED_ARTIFACTS = {
    "mouse_bilstm": "mouse_bilstm.keras",
    "keyboard_model": "keyboard_model.pkl",
    "browser_model": "browser_model.pkl",
    "session_anomaly_model": "session_anomaly_model.pkl",
    "fusion_model": "fusion_model.pkl",
    "mouse_scaler": "mouse_scaler.pkl",
    "keyboard_scaler": "keyboard_scaler.pkl",
    "browser_scaler": "browser_scaler.pkl",
}

CONFIG_ARTIFACTS = {
    "mouse_config": "mouse_config.json",
    "keyboard_config": "keyboard_config.json",
    "browser_config": "browser_config.json",
    "fusion_config": "fusion_config.json",
    "evaluation_metrics": "evaluation_metrics.json",
}


def _load_keras_model(path: Path) -> Any:
    """Use TensorFlow locally if available (unless on Vercel), otherwise pure-NumPy + h5py."""
    if not os.getenv("VERCEL"):
        try:
            import tensorflow as tf  # type: ignore

            return tf.keras.models.load_model(path)
        except ImportError:
            pass
    return NumpyMouseBiLSTM.from_keras_file(path)


class ModelManager:
    """Singleton-style manager for loading and validating TRACEGUARD AI models."""

    def __init__(self, models_dir: Optional[Path] = None):
        self.models_dir = models_dir or config.models_dir
        self.models: Dict[str, Any] = {}
        self.configs: Dict[str, Any] = {}
        self.loaded: bool = False
        self.errors: Dict[str, str] = {}

    def _ensure_artifact(self, filename: str) -> Path:
        path = self.models_dir / filename
        if path.exists():
            return path
        base_url = config.supabase_models_url.rstrip("/")
        if not base_url:
            return path
        self.models_dir.mkdir(parents=True, exist_ok=True)
        url = f"{base_url}/{filename}"
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        urllib.request.urlretrieve(url, tmp_path)
        tmp_path.replace(path)
        return path

    def _ensure_artifact_safe(self, filename: str) -> None:
        try:
            self._ensure_artifact(filename)
        except Exception:
            pass

    def check_availability(self) -> Dict[str, Dict[str, Any]]:
        status: Dict[str, Dict[str, Any]] = {}
        for key, filename in REQUIRED_ARTIFACTS.items():
            path = self.models_dir / filename
            status[key] = {
                "filename": filename,
                "path": str(path),
                "exists": path.exists(),
                "size_bytes": path.stat().st_size if path.exists() else 0,
            }
        return status

    def load_all(self, force_reload: bool = False) -> bool:
        if self.loaded and not force_reload:
            return len(self.errors) == 0

        self.models.clear()
        self.configs.clear()
        self.errors.clear()

        all_files = list(REQUIRED_ARTIFACTS.values()) + list(CONFIG_ARTIFACTS.values())
        missing = [fn for fn in all_files if not (self.models_dir / fn).exists()]
        if missing and config.supabase_models_url:
            with ThreadPoolExecutor(max_workers=6) as pool:
                list(pool.map(lambda fn: self._ensure_artifact_safe(fn), missing))

        for key, filename in REQUIRED_ARTIFACTS.items():
            try:
                path = self._ensure_artifact(filename)
            except Exception as exc:
                self.errors[key] = f"Failed to fetch {filename}: {exc}"
                continue
            if not path.exists():
                self.errors[key] = f"Missing model artifact: {path}"
                continue
            try:
                if filename.endswith(".keras"):
                    self.models[key] = _load_keras_model(path)
                else:
                    loaded_obj = joblib.load(path)
                    # Guard cross-version LogisticRegression pickles (sklearn >=1.8 dropped multi_class)
                    if hasattr(loaded_obj, "coef_") and not hasattr(loaded_obj, "multi_class"):
                        loaded_obj.multi_class = "auto"
                    self.models[key] = loaded_obj
            except Exception as exc:
                self.errors[key] = f"Failed to load {filename}: {exc}"

        for key, filename in CONFIG_ARTIFACTS.items():
            path = self.models_dir / filename
            if path.exists():
                try:
                    self.configs[key] = json.loads(path.read_text())
                except Exception as exc:
                    self.errors[key] = f"Invalid JSON config {filename}: {exc}"

        self.loaded = len(self.errors) == 0
        return self.loaded

    def verify_compatibility(self) -> Dict[str, Any]:
        """Verify loaded model input shapes and scaler dimensions match feature configs."""
        if not self.loaded:
            self.load_all()

        checks: Dict[str, Any] = {"all_ok": True, "details": {}}
        try:
            mouse_shape = tuple(self.models["mouse_bilstm"].input_shape)
            m_cfg = self.configs.get("mouse_config", {})
            expected_shape = (None, m_cfg.get("sequence_length", 50), len(m_cfg.get("features", [])))
            ok = mouse_shape == expected_shape
            checks["details"]["mouse_bilstm"] = {
                "expected_input": expected_shape,
                "actual_input": mouse_shape,
                "ok": ok,
            }
            if not ok:
                checks["all_ok"] = False
        except Exception as exc:
            checks["all_ok"] = False
            checks["details"]["mouse_bilstm"] = {"ok": False, "error": str(exc)}

        for model_key, scaler_key, cfg_key in [
            ("keyboard_model", "keyboard_scaler", "keyboard_config"),
            ("browser_model", "browser_scaler", "browser_config"),
        ]:
            try:
                scaler = self.models[scaler_key]
                model = self.models[model_key]
                cfg = self.configs.get(cfg_key, {})
                n_cfg = len(cfg.get("features", []))
                n_scaler = int(getattr(scaler, "n_features_in_", -1))
                n_model = int(getattr(model, "n_features_in_", -1))
                ok = n_cfg > 0 and n_cfg == n_scaler == n_model
                checks["details"][model_key] = {
                    "config_features": n_cfg,
                    "scaler_features": n_scaler,
                    "model_features": n_model,
                    "ok": ok,
                }
                if not ok:
                    checks["all_ok"] = False
            except Exception as exc:
                checks["all_ok"] = False
                checks["details"][model_key] = {"ok": False, "error": str(exc)}

        if self.errors:
            checks["all_ok"] = False
            checks["errors"] = self.errors
        return checks

    def get_evaluation_metrics(self) -> Dict[str, Any]:
        if "evaluation_metrics" not in self.configs:
            try:
                path = self._ensure_artifact("evaluation_metrics.json")
            except Exception:
                path = self.models_dir / "evaluation_metrics.json"
            if path.exists():
                self.configs["evaluation_metrics"] = json.loads(path.read_text())
        return self.configs.get("evaluation_metrics", {})


model_manager = ModelManager()
