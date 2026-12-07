"""
Database Connection & Session Factory (`backend/app/database/db.py`).

Configured via `SystemConfig.database_url` (supports PostgreSQL with psycopg2
or standalone SQLite when PostgreSQL is unavailable).
"""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from core.system_config import config


def _build_engine():
    url = config.database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from backend.app.database import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
