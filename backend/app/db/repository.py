"""Repository layer — abstracted data access for Dataset, Run, and RunStep.

Routes and agents never touch SQLAlchemy sessions directly;
they go through these repository classes (Dependency Inversion principle).
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import Dataset, Run, RunStep

logger = logging.getLogger(__name__)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


# ──────────────────────────────────────────────
#  DatasetRepository
# ──────────────────────────────────────────────


class DatasetRepository:
    """CRUD operations for the Dataset table."""

    def __init__(self, db: Session):
        self.db = db

    def create_dataset(
        self,
        filename: str,
        original_filename: str,
        file_path: str,
        row_count: int | None = None,
        column_count: int | None = None,
        file_size_bytes: int | None = None,
        file_hash: str | None = None,
    ) -> Dataset:
        ds = Dataset(
            filename=filename,
            original_filename=original_filename,
            file_path=file_path,
            row_count=row_count,
            column_count=column_count,
            file_size_bytes=file_size_bytes,
            file_hash=file_hash,
        )
        self.db.add(ds)
        self.db.commit()
        self.db.refresh(ds)
        logger.info("Dataset created: id=%s file=%s", ds.id, original_filename)
        return ds

    def get_dataset(self, dataset_id: str) -> Dataset | None:
        return self.db.query(Dataset).filter(Dataset.id == dataset_id).first()

    def list_datasets(self) -> list[Dataset]:
        return self.db.query(Dataset).order_by(Dataset.uploaded_at.desc()).all()

    def delete_dataset(self, dataset_id: str) -> bool:
        ds = self.get_dataset(dataset_id)
        if ds is None:
            return False
        self.db.delete(ds)
        self.db.commit()
        logger.info("Dataset deleted: id=%s file=%s", dataset_id, ds.original_filename)
        return True


# ──────────────────────────────────────────────
#  RunRepository
# ──────────────────────────────────────────────


class RunRepository:
    """CRUD operations for the Run table."""

    def __init__(self, db: Session):
        self.db = db

    def create_run(self, dataset_id: str) -> Run:
        run = Run(dataset_id=dataset_id)
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        logger.info("Run created: id=%s dataset=%s", run.id, dataset_id)
        return run

    def get_run(self, run_id: str) -> Run | None:
        return self.db.query(Run).filter(Run.id == run_id).first()

    def update_run_status(self, run_id: str, status: str) -> Run | None:
        run = self.get_run(run_id)
        if run is None:
            logger.warning("Run not found: id=%s", run_id)
            return None
        run.status = status
        if status in ("completed", "failed"):
            run.completed_at = _utcnow()
        self.db.commit()
        self.db.refresh(run)
        logger.info("Run updated: id=%s status=%s", run_id, status)
        return run

    def list_runs_for_dataset(self, dataset_id: str) -> list[Run]:
        return (
            self.db.query(Run)
            .filter(Run.dataset_id == dataset_id)
            .order_by(Run.created_at.desc())
            .all()
        )


# ──────────────────────────────────────────────
#  RunStepRepository
# ──────────────────────────────────────────────


class RunStepRepository:
    """CRUD operations for the RunStep table."""

    def __init__(self, db: Session):
        self.db = db

    def create_step(self, run_id: str, step_name: str) -> RunStep:
        step = RunStep(run_id=run_id, step_name=step_name)
        self.db.add(step)
        self.db.commit()
        self.db.refresh(step)
        return step

    def get_step(self, step_id: str) -> RunStep | None:
        return self.db.query(RunStep).filter(RunStep.id == step_id).first()

    def update_step_status(
        self,
        step_id: str,
        status: str,
        result_json: str | None = None,
        error_message: str | None = None,
    ) -> RunStep | None:
        step = self.get_step(step_id)
        if step is None:
            logger.warning("RunStep not found: id=%s", step_id)
            return None
        step.status = status
        if status in ("completed", "failed"):
            step.completed_at = _utcnow()
        if result_json is not None:
            step.result_json = result_json
        if error_message is not None:
            step.error_message = error_message
        self.db.commit()
        self.db.refresh(step)
        return step

    def list_steps_for_run(self, run_id: str) -> list[RunStep]:
        return (
            self.db.query(RunStep)
            .filter(RunStep.run_id == run_id)
            .order_by(RunStep.started_at)
            .all()
        )
