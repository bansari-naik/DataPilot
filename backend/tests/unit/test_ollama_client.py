"""Unit tests for the OllamaClient (sync HTTP wrapper around Ollama API)."""

import json
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.llm.ollama_client import OllamaClient


# ── Fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def client():
    """OllamaClient instance pointed at a test URL (no real Ollama needed)."""
    return OllamaClient(
        base_url="http://test-ollama:11434",
        model="test-model:latest",
        timeout=30,
    )


def _make_response(status_code: int = 200, json_data: dict | None = None):
    """Build a MagicMock that looks like an httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = json.dumps(json_data) if json_data else ""
    return resp


# ── Helper: patch the shared client ──────────────────────────────────


def _patch_client(client, mock_httpx_client):
    """Replace the internal shared httpx.Client with the mock."""
    client._client = mock_httpx_client
    return mock_httpx_client


# ── Generate ──────────────────────────────────────────────────────────


class TestGenerate:
    """Tests for OllamaClient.generate()."""

    def test_generate_success(self, client):
        """generate() returns the content from a valid response."""
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": "Hello from Ollama!"}}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.generate(prompt="Say hello")

        assert result == "Hello from Ollama!"

    def test_generate_with_system_prompt(self, client):
        """generate() includes system prompt in the request."""
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": "Understood."}}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.generate(
            prompt="Explain this",
            system_prompt="You are a helpful assistant.",
        )

        assert result == "Understood."

        # Verify the request body included the system message
        call_kwargs = mock_httpx.post.call_args
        body = call_kwargs[1]["json"]
        messages = body["messages"]
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are a helpful assistant."
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "Explain this"

    def test_generate_connection_error(self, client):
        """generate() raises ConnectionError when Ollama is unreachable."""
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.side_effect = httpx.ConnectError("Connection refused")
        _patch_client(client, mock_httpx)

        with pytest.raises(ConnectionError, match="Ollama not reachable"):
            client.generate(prompt="test")

    def test_generate_timeout_error(self, client):
        """generate() raises ConnectionError on timeout."""
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.side_effect = httpx.TimeoutException("Timed out")
        _patch_client(client, mock_httpx)

        with pytest.raises(ConnectionError, match="Ollama not reachable"):
            client.generate(prompt="test")

    def test_generate_non_200_status(self, client):
        """generate() raises RuntimeError when API returns non-200."""
        mock_response = _make_response(status_code=500)
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        with pytest.raises(RuntimeError, match="Ollama API returned 500"):
            client.generate(prompt="test")

    def test_generate_unexpected_format(self, client):
        """generate() raises RuntimeError when response is malformed."""
        mock_response = _make_response(json_data={"unexpected": "format"})
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        with pytest.raises(RuntimeError, match="Unexpected Ollama response"):
            client.generate(prompt="test")


# ── Generate Structured ──────────────────────────────────────────────


class TestGenerateStructured:
    """Tests for OllamaClient.generate_structured()."""

    def test_structured_success(self, client):
        """generate_structured() parses JSON response correctly."""
        expected = {"key": "value", "number": 42}
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": json.dumps(expected)}}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.generate_structured(prompt="test")

        assert result == expected

    def test_structured_with_markdown_fences(self, client):
        """generate_structured() strips markdown code fences."""
        raw = '```json\n{"key": "value"}\n```'
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": raw}}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.generate_structured(prompt="test")

        assert result == {"key": "value"}

    def test_structured_with_markdown_fences_no_lang(self, client):
        """generate_structured() strips fences even without language tag."""
        raw = '```\n{"key": "value"}\n```'
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": raw}}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.generate_structured(prompt="test")

        assert result == {"key": "value"}

    def test_structured_non_json_response(self, client):
        """generate_structured() raises ValueError for non-JSON response."""
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": "not valid json"}}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.post.return_value = mock_response
        _patch_client(client, mock_httpx)

        with pytest.raises(ValueError, match="non-JSON response"):
            client.generate_structured(prompt="test")


# ── Is Available ──────────────────────────────────────────────────────


class TestIsAvailable:
    """Tests for OllamaClient.is_available()."""

    def test_is_available_true(self, client):
        """is_available() returns True when model is in the tags list."""
        mock_response = _make_response(
            json_data={
                "models": [
                    {"name": "test-model:latest"},
                    {"name": "other-model:latest"},
                ]
            }
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.get.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.is_available()

        assert result is True

    def test_is_available_model_not_found(self, client):
        """is_available() returns False when model is not pulled."""
        mock_response = _make_response(
            json_data={"models": [{"name": "some-other-model:latest"}]}
        )
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.get.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.is_available()

        assert result is False

    def test_is_available_empty_models(self, client):
        """is_available() returns False when no models are pulled."""
        mock_response = _make_response(json_data={"models": []})
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.get.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.is_available()

        assert result is False

    def test_is_available_connection_error(self, client):
        """is_available() returns False on connection error (no exception)."""
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.get.side_effect = httpx.ConnectError("Connection refused")
        _patch_client(client, mock_httpx)

        result = client.is_available()

        assert result is False

    def test_is_available_non_200(self, client):
        """is_available() returns False on non-200 response."""
        mock_response = _make_response(status_code=500, json_data={})
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.get.return_value = mock_response
        _patch_client(client, mock_httpx)

        result = client.is_available()

        assert result is False

    def test_is_available_timeout(self, client):
        """is_available() returns False on timeout."""
        mock_httpx = MagicMock(spec=httpx.Client)
        mock_httpx.get.side_effect = httpx.TimeoutException("Timed out")
        _patch_client(client, mock_httpx)

        result = client.is_available()

        assert result is False
