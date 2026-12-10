"""
Centralized System Configuration (`core/system_config.py`).

Defines canonical paths, database URI, JWT security parameters, rate limits,
and calibrated trust-score thresholds across all TRACEGUARD subsystems.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    env_path = ROOT_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass
class TrustThresholds:
    trusted_min: float = float(os.getenv("TG_TRUSTED_MIN", "80.0"))
    suspicious_min: float = float(os.getenv("TG_SUSPICIOUS_MIN", "40.0"))
    min_confidence_to_block: float = float(os.getenv("TG_MIN_CONFIDENCE_TO_BLOCK", "0.60"))
    min_observations_to_block: int = int(os.getenv("TG_MIN_OBSERVATIONS_TO_BLOCK", "2"))


@dataclass
class SystemConfig:
    root_dir: Path = ROOT_DIR
    dataset_custom_csv: Path = ROOT_DIR / "traceguard_all_raw_all.csv"
    datasets_dir: Path = ROOT_DIR / "datasets"
    # Models directory (falls back to /tmp/trained_models on serverless if local models aren't bundled)
    models_dir: Path = Path(
        os.getenv(
            "TG_MODELS_DIR",
            str(ROOT_DIR / "trained_models")
            if (ROOT_DIR / "trained_models").exists()
            else "/tmp/trained_models",
        )
    )
    supabase_models_url: str = os.getenv(
        "SUPABASE_MODELS_URL",
        "https://wyhhicpmbhzmisdodqda.supabase.co/storage/v1/object/public/traceguard-models",
    )
    training_dir: Path = ROOT_DIR / "training"
    backend_dir: Path = ROOT_DIR / "backend"
    frontend_dir: Path = ROOT_DIR / "frontend"
    tests_dir: Path = ROOT_DIR / "tests"
    documentation_dir: Path = ROOT_DIR / "documentation"

    # Database: PostgreSQL in production via DATABASE_URL, SQLite fallback when Postgres is not running locally
    # (use /tmp on Vercel serverless where the deployment filesystem is read-only)
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:////tmp/traceguard.db" if os.getenv("VERCEL") else f"sqlite:///{ROOT_DIR / 'traceguard.db'}",
    )

    # Security & JWT
    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY",
        "traceguard-dev-secret-change-in-production-7f9a4b2c8e1d",
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    session_expire_minutes: int = int(os.getenv("SESSION_EXPIRE_MINUTES", "120"))
    retention_days: int = int(os.getenv("DATA_RETENTION_DAYS", "30"))

    # Server endpoints
    backend_host: str = os.getenv("BACKEND_HOST", "127.0.0.1")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    frontend_port: int = int(os.getenv("FRONTEND_PORT", "5173"))
    frontend_url: str = field(
        default_factory=lambda: (
            os.getenv("FRONTEND_URL")
            or (
                f"https://{os.getenv('VERCEL_PROJECT_PRODUCTION_URL') or os.getenv('VERCEL_URL')}"
                if (os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL"))
                else f"http://127.0.0.1:{int(os.getenv('FRONTEND_PORT', '5173'))}"
            )
        )
    )
    cors_origins: List[str] = field(
        default_factory=lambda: (
            [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
            if os.getenv("CORS_ORIGINS")
            else [
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:4173",
                "http://127.0.0.1:4173",
                *[
                    f"https://{host}"
                    for host in (
                        os.getenv("VERCEL_URL"),
                        os.getenv("VERCEL_PROJECT_PRODUCTION_URL"),
                    )
                    if host
                ],
            ]
        )
    )

    # Trust scoring thresholds
    thresholds: TrustThresholds = field(default_factory=TrustThresholds)


config = SystemConfig()
