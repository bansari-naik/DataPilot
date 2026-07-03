"""Shared test fixtures for DataPilot tests.

Provides a test SQLite database (in-memory), a FastAPI TestClient,
and mocked Ollama fixtures for LLM-dependent tests.
"""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.db.models import Base
from app.db.session import get_session
from app.main import app


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh in-memory SQLite database for each test."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def test_client(db_session: Session):
    """FastAPI TestClient that uses the in-memory database."""

    def _get_test_session():
        yield db_session

    # Override the get_session dependency
    app.dependency_overrides[get_session] = _get_test_session

    with TestClient(app) as client:
        yield client

    # Clean up
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def sample_csv_content() -> bytes:
    """Return a small valid CSV as bytes."""
    return b"name,age,salary,department\nAlice,30,70000,Engineering\nBob,25,50000,Marketing\nCharlie,35,100000,Engineering\n"


@pytest.fixture(scope="function")
def sample_csv_file(tmp_path, sample_csv_content) -> str:
    """Write sample CSV to a temp file and return the path."""
    path = tmp_path / "test_data.csv"
    path.write_bytes(sample_csv_content)
    return str(path)


# ── Mocked Ollama Fixtures ────────────────────────────────────────────


def _build_mock_ollama_instance(
    is_available: bool = True, response: dict | None = None
):
    """Build a MagicMock that simulates an OllamaClient instance (sync)."""
    instance = MagicMock()
    instance.is_available = MagicMock(return_value=is_available)
    instance.generate_structured = MagicMock(
        return_value=response
        or {
            "dataset_summary": "Test dataset with 3 rows and 3 columns.",
            "column_explanations": [
                {
                    "column": "x",
                    "issue_found": "No issues detected",
                    "action_taken": "No action needed",
                    "reasoning": "Column is clean.",
                }
            ],
            "overall_recommendation": "Proceed with analysis.",
        }
    )
    return instance


@pytest.fixture(scope="function")
def mocked_ollama_available():
    """Patch OllamaClient so that is_available() returns True
    and generate_structured() returns a canned response.

    This fixture is active for the duration of the test function.
    Use it in tests that need to simulate a working Ollama.
    """
    mock_instance = _build_mock_ollama_instance(is_available=True)
    with patch("app.agents.explainer_agent.OllamaClient", return_value=mock_instance):
        yield mock_instance


@pytest.fixture(scope="function")
def mocked_ollama_unavailable():
    """Patch OllamaClient so that is_available() returns False.

    Use in tests that simulate Ollama being unreachable.
    """
    mock_instance = _build_mock_ollama_instance(is_available=False)
    with patch("app.agents.explainer_agent.OllamaClient", return_value=mock_instance):
        yield mock_instance
