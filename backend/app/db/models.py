"""SQLAlchemy ORM models for the DataPilot database.

Tables:
  - dataset: metadata about each uploaded CSV
  - run:   pipeline execution record
  - run_step: individual agent step within a run
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class Dataset(Base):
    __tablename__ = "dataset"

    id = Column(Text, primary_key=True, default=_uuid)
    filename = Column(Text, nullable=False)  # UUID-prefixed name on disk
    original_filename = Column(Text, nullable=False)  # user's original filename
    file_path = Column(Text, nullable=False)
    uploaded_at = Column(Text, nullable=False, default=_utcnow)
    row_count = Column(Integer, nullable=True)
    column_count = Column(Integer, nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    file_hash = Column(Text, nullable=True)  # SHA-256 hex digest

    # Relationships
    runs = relationship("Run", back_populates="dataset", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Dataset id={self.id} file={self.original_filename}>"


class Run(Base):
    __tablename__ = "run"

    id = Column(Text, primary_key=True, default=_uuid)
    dataset_id = Column(Text, ForeignKey("dataset.id"), nullable=False)
    status = Column(
        Text, nullable=False, default="pending"
    )  # pending|running|completed|failed
    created_at = Column(Text, nullable=False, default=_utcnow)
    completed_at = Column(Text, nullable=True)

    # Relationships
    dataset = relationship("Dataset", back_populates="runs")
    steps = relationship("RunStep", back_populates="run", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Run id={self.id} dataset={self.dataset_id} status={self.status}>"


class RunStep(Base):
    __tablename__ = "run_step"

    id = Column(Text, primary_key=True, default=_uuid)
    run_id = Column(Text, ForeignKey("run.id"), nullable=False)
    step_name = Column(Text, nullable=False)
    status = Column(
        Text, nullable=False, default="pending"
    )  # pending|running|completed|failed
    started_at = Column(Text, nullable=True, default=_utcnow)
    completed_at = Column(Text, nullable=True)
    result_json = Column(Text, nullable=True)  # JSON-serialized step output
    error_message = Column(Text, nullable=True)

    # Relationships
    run = relationship("Run", back_populates="steps")

    def __repr__(self) -> str:
        return f"<RunStep id={self.id} run={self.run_id} step={self.step_name}>"
