"""Pydantic schemas for dataset-related API endpoints."""

from pydantic import BaseModel


class DatasetResponse(BaseModel):
    """Public representation of a dataset."""

    id: str
    filename: str
    original_filename: str
    uploaded_at: str
    row_count: int | None = None
    column_count: int | None = None
    file_size_bytes: int | None = None
    file_hash: str | None = None

    model_config = {"from_attributes": True}


class DatasetListResponse(BaseModel):
    """List of datasets."""

    datasets: list[DatasetResponse]


class UploadResponse(BaseModel):
    """Response returned after a successful CSV upload."""

    dataset_id: str
    message: str
    profile: dict | None = None


class DatasetDeleteResponse(BaseModel):
    """Response returned after dataset deletion."""

    success: bool
    message: str
