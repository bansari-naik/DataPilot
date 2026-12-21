"""SQLAlchemy engine, session factory, and DB initialisation."""

import logging
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.db.models import Base

logger = logging.getLogger(__name__)

# Lazy-init engine + sessionmaker (avoids circular imports at module level)
_engine = None
_SessionLocal = None


def get_engine():
    """Create (or return existing) SQLAlchemy engine for SQLite."""
    global _engine
    if _engine is None:
        url = make_url(settings.database_url)
        if url.database and url.database != ":memory:" and not url.query.get("uri"):
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(
            url,
            connect_args={"check_same_thread": False},  # required for SQLite + FastAPI
            echo=False,  # set to True for SQL debug
        )
        logger.info("SQLAlchemy engine created")
    return _engine


def _get_session_local():
    """Return (or create) a sessionmaker bound to the engine."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _SessionLocal


def get_session() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a DB session.

    Usage:
        @app.get("/items")
        def list_items(db: Session = Depends(get_session)):
            ...
    """
    session_local = _get_session_local()
    session = session_local()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """Create all tables if they don't exist.

    Safe to call multiple times — SQLAlchemy uses IF NOT EXISTS internally.
    """
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created / verified.")
