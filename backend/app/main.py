"""
TRACEGUARD FastAPI Backend Application (`backend/app/main.py`).
"""

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _BACKEND_ROOT.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))
if (_REPO_ROOT / "core").exists() and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from backend.app.api.routes import router
from backend.app.database.db import SessionLocal, init_db
from backend.app.services.session_service import purge_expired_records, seed_initial_data
from core.model_manager import model_manager
from core.system_config import config


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    model_manager.load_all()
    db = SessionLocal()
    try:
        seed_initial_data(db)
        purge_expired_records(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TRACEGUARD AI Behavioural Cybersecurity API",
    version="1.0.0",
    description="Real-time multimodal bot detection using Mouse BiLSTM, Keyboard RF, Browser+Session RF/IsolationForest, and Multimodal Fusion.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(router)


@app.get("/")
def root_info():
    return {
        "service": "TRACEGUARD AI Backend",
        "status": "ok",
        "docs": "/docs",
        "frontend_url": config.frontend_url,
    }
