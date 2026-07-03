"""Application configuration via Pydantic Settings.

All tunable defaults are defined here, not hardcoded in business logic.
"""

import logging
import sys

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    # ── Ollama (AI layer, used from M2 onwards) ──
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model_name: str = "qwen2.5-coder:7b"
    ollama_timeout: int = 60

    # ── Database ──
    database_url: str = "sqlite:///./data/runs.db"

    # ── File uploads ──
    upload_dir: str = "data/uploads"
    max_upload_size_mb: int = 200

    # ── Profiling defaults ──
    iqr_multiplier: float = 1.5
    null_threshold_pct: float = 50.0

    # ── Logging ──
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


# Global singleton — import this in other modules
settings = Settings()


def setup_logging() -> None:
    """Configure structured logging for the application."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)  # quiet SQLAlchemy
