"""Synchronous HTTP client for Ollama API using the OpenAI-compatible endpoint.

Uses httpx (already a dependency) to call Ollama's /v1/chat/completions
endpoint synchronously.  Gracefully handles connection errors so the caller
can degrade.  No asyncio — safe to call from any thread / background task.
"""

import json
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Default timeout for Ollama requests (model loading can be slow first time)
DEFAULT_TIMEOUT = 120.0


class OllamaClient:
    """Synchronous HTTP client for Ollama's OpenAI-compatible API.

    Args:
        base_url: Ollama server URL (default from config).
        model: Model name to use (default from config).
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model_name
        self.timeout = timeout or DEFAULT_TIMEOUT
        self._chat_url = f"{self.base_url}/v1/chat/completions"

    # ── Internal: shared httpx.Client (lazy, per-instance) ──────────

    def _get_client(self) -> httpx.Client:
        """Return a shared sync httpx client for this instance."""
        if not hasattr(self, "_client"):
            self._client = httpx.Client(timeout=self.timeout)
        return self._client

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> str:
        """Send a chat completion request and return the response text.

        Args:
            prompt: The user message / prompt.
            system_prompt: Optional system message.
            temperature: Sampling temperature (low = more deterministic).
            max_tokens: Maximum tokens in the response.

        Returns:
            The response text content.

        Raises:
            ConnectionError: If Ollama is unreachable.
            RuntimeError: If the API returns a non-200 status.
        """
        messages: list[dict] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        body = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }

        logger.debug(
            "Ollama: POST %s model=%s messages=%d",
            self._chat_url,
            self.model,
            len(messages),
        )

        try:
            client = self._get_client()
            resp = client.post(self._chat_url, json=body)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise ConnectionError(
                f"Ollama not reachable at {self.base_url}: {exc}"
            ) from exc

        if resp.status_code != 200:
            raise RuntimeError(
                f"Ollama API returned {resp.status_code}: {resp.text[:200]}"
            )

        data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise RuntimeError(
                f"Unexpected Ollama response format: {json.dumps(data, indent=2)[:300]}"
            ) from exc

        logger.debug("Ollama: response received (%d chars)", len(content))
        return content

    def generate_structured(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> dict:
        """Call generate() and parse the response as JSON.

        Returns:
            Parsed JSON dict.

        Raises:
            ValueError: If the response is not valid JSON.
        """
        text = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        # Strip markdown code fences if present
        text = text.strip()
        if text.startswith("```"):
            # Remove ```json ... ``` fences
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Ollama returned non-JSON response: {text[:300]}"
            ) from exc

    def is_available(self) -> bool:
        """Check if Ollama is running and the configured model is available.

        Hits the /api/tags endpoint to list available models.
        Returns False on any connection error.
        """
        tags_url = f"{self.base_url}/api/tags"
        try:
            client = self._get_client()
            resp = client.get(tags_url)
            if resp.status_code != 200:
                logger.warning(
                    "Ollama availability check returned %s", resp.status_code
                )
                return False

            models = resp.json().get("models", [])
            available = any(m.get("name") == self.model for m in models)
            if not available:
                logger.warning(
                    "Ollama model '%s' not found among %d available models",
                    self.model,
                    len(models),
                )
            return available
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.warning("Ollama not available: %s", exc)
            return False
