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


class ColumnDistributionResponse(BaseModel):
    """Response for a column's value distribution."""

    column: str
    dtype: str  # "numeric" or "categorical"
    histogram: list[dict] | None = None  # [{bin_start, bin_end, count}] for numeric
    value_counts: list[dict] | None = None  # [{value, count}] for categorical
    total_count: int


class ColumnStatsResponse(BaseModel):
    """Summary statistics for a numeric column."""

    column: str
    min: float | None = None
    q1: float | None = None
    median: float | None = None
    q3: float | None = None
    max: float | None = None
    mean: float | None = None
    std: float | None = None
    null_count: int = 0
    total_count: int


class NullMatrixResponse(BaseModel):
    """Boolean null-presence matrix for visualization."""

    columns: list[str]
    null_matrix: list[list[bool]]  # sampled_rows × columns
    total_rows: int
    sampled_rows: int
