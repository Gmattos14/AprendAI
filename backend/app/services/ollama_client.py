"""Ollama client — HTTP interface to the local Ollama LLM server."""

import hashlib
import json
import re
import time

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class OllamaClient:
    """Client for the Ollama REST API."""

    def __init__(
        self,
        base_url: str = settings.OLLAMA_BASE_URL,
        model: str = settings.OLLAMA_MODEL,
        timeout: int = settings.OLLAMA_TIMEOUT,
    ) -> None:
        self.base_url = base_url
        self.model = model
        self.timeout = timeout

    def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        options: dict | None = None,
    ) -> dict:
        """Call Ollama /api/generate synchronously and return parsed JSON response."""
        start = time.monotonic()
        try:
            merged_options = {"temperature": temperature}
            if options:
                merged_options.update(options)

            response = httpx.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": merged_options,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            duration = time.monotonic() - start
            logger.info(
                "ollama_call",
                model=self.model,
                duration_s=round(duration, 2),
                status=response.status_code,
            )
            return response.json()
        except httpx.HTTPError as exc:
            duration = time.monotonic() - start
            logger.error(
                "ollama_call_error",
                model=self.model,
                duration_s=round(duration, 2),
                error=str(exc),
            )
            raise

    def is_healthy(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except httpx.HTTPError:
            return False


def parse_llm_json(raw_response: str) -> dict:
    """Extract JSON from LLM response, tolerating extra text."""
    match = re.search(r"\{.*\}", raw_response, re.DOTALL)
    if not match:
        raise ValueError("Resposta do LLM não contém JSON válido")
    return json.loads(match.group())


def prompt_hash(prompt: str) -> str:
    """Create a stable hash of a prompt for caching."""
    return hashlib.sha256(prompt.encode()).hexdigest()[:16]


# Module-level singleton
ollama_client = OllamaClient()
