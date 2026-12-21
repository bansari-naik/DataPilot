"""Application configuration via Pydantic Settings.

All tunable defaults are defined here, not hardcoded in business logic.
"""

import logging
import sys
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    deploy_mode: Literal["local", "public"] = "local"
    secret_key: SecretStr | None = None
    data_dir: Path = Path("data")
    cors_origins: str = "http://localhost:5173"
    serve_frontend: bool = False
    data_ttl_hours: int = Field(default=24, gt=0)

    llm_provider: Literal["groq", "ollama", "fake"] = "ollama"
    groq_api_key: SecretStr | None = None
    groq_model_smart: str = "llama-3.3-70b-versatile"
    groq_model_fast: str = "llama-3.1-8b-instant"
    llm_fake_script: Path | None = None
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model_name: str = "qwen2.5-coder:7b"
    ollama_timeout: int = Field(default=120, gt=0)
    llm_tpm_budget: int = Field(default=9000, gt=0)
    llm_rpm_budget: int = Field(default=25, gt=0)
    llm_max_retries: int = Field(default=3, ge=0)
    privacy_mode: Literal["standard", "strict"] = "standard"

    agent_max_steps: int = Field(default=6, gt=0)
    agent_max_sql_repairs: int = Field(default=3, ge=0)
    agent_context_token_budget: int = Field(default=1500, gt=0)
    agent_history_token_budget: int = Field(default=1200, gt=0)
    tool_result_preview_rows: int = Field(default=20, gt=0)
    tool_result_cell_chars: int = Field(default=60, gt=0)

    sql_max_rows: int = Field(default=10000, gt=0)
    sql_client_rows: int = Field(default=1000, gt=0)
    sql_timeout_seconds: int = Field(default=15, gt=0)
    enable_external_db: bool = True
    allow_private_db_hosts: bool = True
    enable_python_editor: bool = True
    py_timeout_seconds: int = Field(default=20, gt=0)
    py_memory_mb: int = Field(default=1024, gt=0)
    py_max_output_kb: int = Field(default=512, gt=0)
    rl_chat_per_hour: int = Field(default=20, gt=0)
    rl_uploads_per_hour: int = Field(default=10, gt=0)
    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr | None = None

    # ── Database ──
    database_url: str = "sqlite:///./data/runs.db"

    # ── File uploads ──
    upload_dir: str = "data/uploads"
    max_upload_size_mb: int = Field(
        default=200,
        gt=0,
        validation_alias=AliasChoices("max_upload_mb", "max_upload_size_mb"),
    )

    # ── Profiling defaults ──
    iqr_multiplier: float = 1.5
    null_threshold_pct: float = 50.0

    # ── Logging ──
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @model_validator(mode="after")
    def apply_deployment_defaults(self) -> "Settings":
        supplied = self.model_fields_set.copy()
        if "database_url" not in supplied:
            self.database_url = f"sqlite:///{(self.data_dir / 'runs.db').as_posix()}"
        if "upload_dir" not in supplied:
            self.upload_dir = str(self.data_dir / "uploads")
        if self.deploy_mode == "public":
            defaults = {
                "max_upload_size_mb": 25,
                "enable_external_db": False,
                "allow_private_db_hosts": False,
                "enable_python_editor": False,
            }
            for field, value in defaults.items():
                if field not in supplied:
                    setattr(self, field, value)
        return self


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
