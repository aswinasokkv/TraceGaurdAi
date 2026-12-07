"""
Pipeline Manager (`core/pipeline_manager.py`).

Provides programmatic access to dataset inspection, preprocessing, training,
and evaluation pipelines for TRACEGUARD_CORE.py.
"""

from typing import Any, Dict


def run_inspection_pipeline() -> Dict[str, Any]:
    from training.inspect_datasets import run_inspection
    return run_inspection(save_json=True)


def run_preprocessing_pipeline() -> Dict[str, Any]:
    from training.preprocess_mouse import run_preprocess_mouse
    from training.preprocess_keyboard import run_preprocess_keyboard
    from training.preprocess_browser import run_preprocess_browser

    return {
        "mouse": run_preprocess_mouse(),
        "keyboard": run_preprocess_keyboard(),
        "browser": run_preprocess_browser(),
    }


def run_training_pipeline() -> Dict[str, Any]:
    from training.train_mouse_bilstm import train_mouse_model
    from training.train_keyboard_model import train_keyboard_models
    from training.train_browser_model import train_browser_models
    from training.train_fusion_model import train_fusion

    prep = run_preprocessing_pipeline()
    mouse_res = train_mouse_model()
    kb_res = train_keyboard_models()
    br_res = train_browser_models()
    fus_res = train_fusion()
    return {
        "preprocessing": prep,
        "mouse": mouse_res,
        "keyboard": kb_res,
        "browser": br_res,
        "fusion": fus_res,
    }


def run_evaluation_pipeline() -> Dict[str, Any]:
    from training.evaluate_models import evaluate_all
    return evaluate_all()
