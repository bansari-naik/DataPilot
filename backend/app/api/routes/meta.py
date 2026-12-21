"""Public application metadata for the frontend."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/api/meta", tags=["meta"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    uptime_s: float


class FeatureFlags(BaseModel):
    external_db: bool
    python_editor: bool


class ConfigResponse(BaseModel):
    deploy_mode: Literal["local", "public"]
    max_upload_mb: int
    features: FeatureFlags


@router.get("/config", response_model=ConfigResponse)
def get_config() -> ConfigResponse:
    return ConfigResponse(
        deploy_mode=settings.deploy_mode,
        max_upload_mb=settings.max_upload_size_mb,
        features=FeatureFlags(
            external_db=settings.enable_external_db,
            python_editor=settings.enable_python_editor,
        ),
    )
