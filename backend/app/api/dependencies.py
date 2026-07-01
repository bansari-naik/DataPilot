"""FastAPI dependency injection for shared resources."""

import logging
from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.repository import DatasetRepository, RunRepository, RunStepRepository
from app.db.session import get_session as _get_session

logger = logging.getLogger(__name__)


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session (FastAPI dependency)."""
    yield from _get_session()


def get_dataset_repo(db: Session = Depends(get_db)) -> DatasetRepository:
    """Return a DatasetRepository bound to the current session."""
    return DatasetRepository(db)


def get_run_repo(db: Session = Depends(get_db)) -> RunRepository:
    """Return a RunRepository bound to the current session."""
    return RunRepository(db)


def get_run_step_repo(db: Session = Depends(get_db)) -> RunStepRepository:
    """Return a RunStepRepository bound to the current session."""
    return RunStepRepository(db)
