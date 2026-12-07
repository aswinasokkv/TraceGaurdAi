"""
Source Code Registry (`core/source_registry.py`).

Maintains an authoritative index of every TRACEGUARD module, its file location,
category, and responsibility so `TRACEGUARD_CORE.py source` can inspect and
navigate the entire modular architecture.
"""

from pathlib import Path
from typing import Dict, List

from core.system_config import ROOT_DIR


SOURCE_MODULES: List[Dict[str, str]] = [
    # Core Control Plane
    {
        "name": "TRACEGUARD_CORE",
        "category": "Core Controller",
        "path": "TRACEGUARD_CORE.py",
        "responsibility": "Central CLI entry point & controller managing models, pipelines, backend, frontend, and tests.",
    },
    {
        "name": "system_config",
        "category": "Core Controller",
        "path": "core/system_config.py",
        "responsibility": "Centralized environment loading, filesystem paths, database URI, JWT, and calibrated trust thresholds.",
    },
    {
        "name": "model_manager",
        "category": "Core Controller",
        "path": "core/model_manager.py",
        "responsibility": "Loads trained .keras and .pkl models, scalers, and verifies feature-shape compatibility.",
    },
    {
        "name": "pipeline_manager",
        "category": "Core Controller",
        "path": "core/pipeline_manager.py",
        "responsibility": "Orchestrates dataset inspection, preprocessing, training, and evaluation pipelines.",
    },
    {
        "name": "source_registry",
        "category": "Core Controller",
        "path": "core/source_registry.py",
        "responsibility": "Authoritative module directory mapping all project files to their responsibilities.",
    },
    # Feature Extraction & Preprocessing
    {
        "name": "mouse_features",
        "category": "AI Feature Extraction",
        "path": "ai/feature_extraction/mouse_features.py",
        "responsibility": "Extracts 50x7 kinematic sequences (dx, dy, dt, velocity, acceleration, curvature, 0.5-order fractional derivative) and summary stats.",
    },
    {
        "name": "keyboard_features",
        "category": "AI Feature Extraction",
        "path": "ai/feature_extraction/keyboard_features.py",
        "responsibility": "Extracts 16 timing-only keystroke features (hold duration, flight intervals, typing rhythm, pauses) with zero content capture.",
    },
    {
        "name": "browser_features",
        "category": "AI Feature Extraction",
        "path": "ai/feature_extraction/browser_features.py",
        "responsibility": "Extracts click frequency/intervals, scroll speed/intervals, navigation timing, and repetition regularity.",
    },
    {
        "name": "session_features",
        "category": "AI Feature Extraction",
        "path": "ai/feature_extraction/session_features.py",
        "responsibility": "Extracts session duration, event rates, modality ratios, burstiness index, and repeated-action ratios.",
    },
    {
        "name": "session_splitter",
        "category": "AI Preprocessing",
        "path": "ai/preprocessing/session_splitter.py",
        "responsibility": "Deterministic session-grouped train/val/test splitter preventing any cross-split session leakage.",
    },
    # Inference & Training
    {
        "name": "predictor",
        "category": "AI Inference",
        "path": "ai/inference/predictor.py",
        "responsibility": "Real-time multimodal predictor combining Mouse BiLSTM, Keyboard RF, Browser RF, IsolationForest, and Fusion model.",
    },
    {
        "name": "inspect_datasets",
        "category": "Training Pipeline",
        "path": "training/inspect_datasets.py",
        "responsibility": "Audits workspace and public benchmark datasets and outputs inspection metrics.",
    },
    {
        "name": "preprocess_mouse",
        "category": "Training Pipeline",
        "path": "training/preprocess_mouse.py",
        "responsibility": "Preprocesses custom mouse streams + Balabit human RDP benchmark and fits mouse RobustScaler.",
    },
    {
        "name": "preprocess_keyboard",
        "category": "Training Pipeline",
        "path": "training/preprocess_keyboard.py",
        "responsibility": "Preprocesses custom keystroke windows + CMU Keystroke human benchmark and fits keyboard StandardScaler.",
    },
    {
        "name": "preprocess_browser",
        "category": "Training Pipeline",
        "path": "training/preprocess_browser.py",
        "responsibility": "Preprocesses browser + session interaction windows (stripping harness markers) and fits browser StandardScaler.",
    },
    {
        "name": "train_mouse_bilstm",
        "category": "Training Pipeline",
        "path": "training/train_mouse_bilstm.py",
        "responsibility": "Trains the Bidirectional LSTM mouse classifier and saves trained_models/mouse_bilstm.keras.",
    },
    {
        "name": "train_keyboard_model",
        "category": "Training Pipeline",
        "path": "training/train_keyboard_model.py",
        "responsibility": "Trains Random Forest & benchmarks experimental BiLSTM on timing-only keyboard features.",
    },
    {
        "name": "train_browser_model",
        "category": "Training Pipeline",
        "path": "training/train_browser_model.py",
        "responsibility": "Trains Random Forest and Isolation Forest on browser + session behaviour windows.",
    },
    {
        "name": "train_fusion_model",
        "category": "Training Pipeline",
        "path": "training/train_fusion_model.py",
        "responsibility": "Trains calibrated Multimodal Fusion model on 5-fold out-of-fold predictions with modality-missing masking.",
    },
    {
        "name": "evaluate_models",
        "category": "Training Pipeline",
        "path": "training/evaluate_models.py",
        "responsibility": "Evaluates all models on held-out test sessions, generates plots, and writes MODEL_REPORT.md.",
    },
    # FastAPI Backend
    {
        "name": "backend_main",
        "category": "Backend API",
        "path": "backend/app/main.py",
        "responsibility": "FastAPI application entry point with CORS, rate limiting, WebSocket hub, and router registration.",
    },
    {
        "name": "db_connection",
        "category": "Backend Database",
        "path": "backend/app/database/db.py",
        "responsibility": "SQLAlchemy engine, session factory, and schema initialization (PostgreSQL or local SQLite fallback).",
    },
    {
        "name": "db_models",
        "category": "Backend Database",
        "path": "backend/app/database/models.py",
        "responsibility": "ORM tables: Users, Sessions, BehaviourEvents, Predictions, SecurityEvents, ModelMetrics.",
    },
    {
        "name": "security_auth",
        "category": "Backend Security",
        "path": "backend/app/security/auth.py",
        "responsibility": "Password hashing (bcrypt), JWT creation/verification, and role-based admin/session guards.",
    },
    {
        "name": "active_defence",
        "category": "Backend Security",
        "path": "backend/app/security/defence.py",
        "responsibility": "Server-side session blocking, token revocation, rate limiting, and admin override service.",
    },
    {
        "name": "inference_service",
        "category": "Backend Services",
        "path": "backend/app/services/session_service.py",
        "responsibility": "Maintains per-session sliding windows, runs AI inference, persists predictions, and broadcasts WebSocket updates.",
    },
    {
        "name": "api_routes",
        "category": "Backend API",
        "path": "backend/app/api/routes.py",
        "responsibility": "REST & WebSocket endpoints (/api/session/*, /api/behaviour/events, /api/predict, /api/admin/*, /api/auth/*, /api/resources/*).",
    },
    # Frontend
    {
        "name": "behaviour_tracker",
        "category": "Frontend Tracker",
        "path": "frontend/src/trackers/behaviourTracker.js",
        "responsibility": "Privacy-safe background telemetry collector (mouse coords, timing-only keyboard, scroll/click/nav) with batching.",
    },
    {
        "name": "api_service",
        "category": "Frontend Services",
        "path": "frontend/src/services/api.js",
        "responsibility": "REST & WebSocket client connecting React UI with FastAPI backend.",
    },
    {
        "name": "admin_dashboard",
        "category": "Frontend Dashboard",
        "path": "frontend/src/dashboard/AdminDashboard.jsx",
        "responsibility": "Live cybersecurity monitoring console with WebSocket stream, Recharts analytics, alerts, and session inspector.",
    },
    {
        "name": "floating_simulator",
        "category": "Frontend Simulator",
        "path": "frontend/src/components/FloatingSimulator.jsx",
        "responsibility": "Floating on-page Bot vs Human simulator that scrolls main pages, types into real inputs, and triggers full-page lock on bot detection.",
    },
    # Tests
    {
        "name": "test_suite",
        "category": "Testing",
        "path": "tests/test_traceguard.py",
        "responsibility": "Pytest integration suite testing AI inference, bot attack simulations, human flows, server blocking, and API security.",
    },
    {
        "name": "playwright_e2e",
        "category": "Testing",
        "path": "tests/test_playwright_e2e.py",
        "responsibility": "Playwright end-to-end browser verification of human vs automated bot behaviour and admin dashboard.",
    },
    {
        "name": "simulate_visitors",
        "category": "Simulation",
        "path": "scripts/simulate_visitors.py",
        "responsibility": "Human vs Bot visitor simulator (API & Playwright browser) for live demonstrations and dashboard testing.",
    },
]


def list_modules(check_exists: bool = True) -> List[Dict[str, str]]:
    result = []
    for mod in SOURCE_MODULES:
        item = dict(mod)
        if check_exists:
            full_path = ROOT_DIR / mod["path"]
            item["exists"] = full_path.exists()
            item["abs_path"] = str(full_path)
        result.append(item)
    return result
