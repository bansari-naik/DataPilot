"""Unit tests for the OllamaClient (thin HTTP wrapper around Ollama API)."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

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


@pytest.fixture
def mock_async_client():
    """Fixture that patches httpx.AsyncClient and returns the mock instance.

    Usage in test::

        def test_something(self, mock_async_client):
            mock_async_client.post.return_value = mock_response
            ...
    """
    with patch("httpx.AsyncClient", autospec=True) as mock:
        # __aenter__ returns the async client instance itself (standard pattern)
        mock_instance = mock.return_value
        mock_instance.__aenter__.return_value = mock_instance
        yield mock_instance


def _make_response(status_code: int = 200, json_data: dict | None = None):
    """Build a MagicMock that looks like an httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = json.dumps(json_data) if json_data else ""
    return resp


# ── Generate ──────────────────────────────────────────────────────────


class TestGenerate:
    """Tests for OllamaClient.generate()."""

    @pytest.mark.asyncio
    async def test_generate_success(self, client):
        """generate() returns the content from a valid response."""
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": "Hello from Ollama!"}}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            result = await client.generate(prompt="Say hello")

        assert result == "Hello from Ollama!"

    @pytest.mark.asyncio
    async def test_generate_with_system_prompt(self, client):
        """generate() includes system prompt in the request."""
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": "Understood."}}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            result = await client.generate(
                prompt="Explain this",
                system_prompt="You are a helpful assistant.",
            )

        assert result == "Understood."

        # Verify the request body included the system message
        call_kwargs = mock_instance.post.call_args
        body = call_kwargs[1]["json"]
        messages = body["messages"]
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are a helpful assistant."
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "Explain this"

    @pytest.mark.asyncio
    async def test_generate_connection_error(self, client):
        """generate() raises ConnectionError when Ollama is unreachable."""
        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(
                side_effect=httpx.ConnectError("Connection refused")
            )

            with pytest.raises(ConnectionError, match="Ollama not reachable"):
                await client.generate(prompt="test")

    @pytest.mark.asyncio
    async def test_generate_timeout_error(self, client):
        """generate() raises ConnectionError on timeout."""
        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(
                side_effect=httpx.TimeoutException("Timed out")
            )

            with pytest.raises(ConnectionError, match="Ollama not reachable"):
                await client.generate(prompt="test")

    @pytest.mark.asyncio
    async def test_generate_non_200_status(self, client):
        """generate() raises RuntimeError when API returns non-200."""
        mock_response = _make_response(status_code=500)

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            with pytest.raises(RuntimeError, match="Ollama API returned 500"):
                await client.generate(prompt="test")

    @pytest.mark.asyncio
    async def test_generate_unexpected_format(self, client):
        """generate() raises RuntimeError when response is malformed."""
        mock_response = _make_response(json_data={"unexpected": "format"})

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            with pytest.raises(RuntimeError, match="Unexpected Ollama response"):
                await client.generate(prompt="test")


# ── Generate Structured ──────────────────────────────────────────────


class TestGenerateStructured:
    """Tests for OllamaClient.generate_structured()."""

    @pytest.mark.asyncio
    async def test_structured_success(self, client):
        """generate_structured() parses JSON response correctly."""
        expected = {"key": "value", "number": 42}
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": json.dumps(expected)}}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            result = await client.generate_structured(prompt="test")

        assert result == expected

    @pytest.mark.asyncio
    async def test_structured_with_markdown_fences(self, client):
        """generate_structured() strips markdown code fences."""
        raw = '```json\n{"key": "value"}\n```'
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": raw}}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            result = await client.generate_structured(prompt="test")

        assert result == {"key": "value"}

    @pytest.mark.asyncio
    async def test_structured_with_markdown_fences_no_lang(self, client):
        """generate_structured() strips fences even without language tag."""
        raw = '```\n{"key": "value"}\n```'
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": raw}}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            result = await client.generate_structured(prompt="test")

        assert result == {"key": "value"}

    @pytest.mark.asyncio
    async def test_structured_non_json_response(self, client):
        """generate_structured() raises ValueError for non-JSON response."""
        mock_response = _make_response(
            json_data={"choices": [{"message": {"content": "not valid json"}}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.post = AsyncMock(return_value=mock_response)

            with pytest.raises(ValueError, match="non-JSON response"):
                await client.generate_structured(prompt="test")


# ── Is Available ──────────────────────────────────────────────────────


class TestIsAvailable:
    """Tests for OllamaClient.is_available()."""

    @pytest.mark.asyncio
    async def test_is_available_true(self, client):
        """is_available() returns True when model is in the tags list."""
        mock_response = _make_response(
            json_data={
                "models": [
                    {"name": "test-model:latest"},
                    {"name": "other-model:latest"},
                ]
            }
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.get = AsyncMock(return_value=mock_response)

            result = await client.is_available()

        assert result is True

    @pytest.mark.asyncio
    async def test_is_available_model_not_found(self, client):
        """is_available() returns False when model is not pulled."""
        mock_response = _make_response(
            json_data={"models": [{"name": "some-other-model:latest"}]}
        )

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.get = AsyncMock(return_value=mock_response)

            result = await client.is_available()

        assert result is False

    @pytest.mark.asyncio
    async def test_is_available_empty_models(self, client):
        """is_available() returns False when no models are pulled."""
        mock_response = _make_response(json_data={"models": []})

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.get = AsyncMock(return_value=mock_response)

            result = await client.is_available()

        assert result is False

    @pytest.mark.asyncio
    async def test_is_available_connection_error(self, client):
        """is_available() returns False on connection error (no exception)."""
        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.get = AsyncMock(
                side_effect=httpx.ConnectError("Connection refused")
            )

            result = await client.is_available()

        assert result is False

    @pytest.mark.asyncio
    async def test_is_available_non_200(self, client):
        """is_available() returns False on non-200 response."""
        mock_response = _make_response(status_code=500, json_data={})

        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.get = AsyncMock(return_value=mock_response)

            result = await client.is_available()

        assert result is False

    @pytest.mark.asyncio
    async def test_is_available_timeout(self, client):
        """is_available() returns False on timeout."""
        with patch("httpx.AsyncClient", autospec=True) as mock_class:
            mock_instance = mock_class.return_value
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.get = AsyncMock(
                side_effect=httpx.TimeoutException("Timed out")
            )

            result = await client.is_available()

        assert result is False
