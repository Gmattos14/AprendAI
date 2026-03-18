"""Ollama-backed agent for patch generation using qwen3.5."""

from __future__ import annotations

import httpx
import time

from ai_system.models import CandidateProposal, Subtask
from app.services.ollama_client import OllamaClient


class OllamaAgent:
    """Uses Ollama to generate candidate patches for a subtask."""

    agent_type = "ollama"

    def __init__(
        self,
        model: str = "qwen3.5:latest",
        temperature: float = 0.1,
        timeout: int = 20,
        cooldown_seconds: int = 300,
    ) -> None:
        self._temperature = temperature
        self._requested_model = model
        self._resolved_model: str | None = None
        self._client = OllamaClient(model=model, timeout=timeout)
        self._cooldown_seconds = cooldown_seconds
        self._disabled_until = 0.0

    def propose(self, subtask: Subtask) -> CandidateProposal | None:
        """Return a candidate proposal, or None if Ollama is unavailable/fails."""
        if time.time() < self._disabled_until:
            return None

        if not self._client.is_healthy():
            return None

        self._ensure_model_resolution()

        prompt = (
            "You are a senior software engineer. Produce one concise git patch proposal. "
            "Return plain text only using this format:\n"
            "PATCH:\n<diff-like patch text>\n"
            "RATIONALE:\n<one sentence rationale>\n"
            "Constraints: keep low risk, preserve behavior, and target this subtask.\n"
            f"Subtask title: {subtask.title}\n"
            f"Success criteria: {subtask.success_criteria}\n"
        )

        try:
            payload = self._client.generate(
                prompt=prompt,
                temperature=self._temperature,
                options={"num_predict": 160},
            )
            raw = str(payload.get("response", "")).strip()
            patch, rationale = self._extract_sections(raw)
            if not patch:
                return None

            return CandidateProposal(
                agent_type=self.agent_type,
                patch=patch,
                rationale=rationale or "Patch suggested by Ollama qwen3.5.",
                performance_hint=0.7,
                maintainability_hint=0.68,
                simplicity_hint=0.62,
                risk_hint=0.18,
            )
        except Exception:
            # Avoid repeated slow failures during the same run.
            self._disabled_until = time.time() + self._cooldown_seconds
            return None

    def _ensure_model_resolution(self) -> None:
        """Resolve family aliases like qwen3.5:latest to installed model tags."""
        if self._resolved_model is not None:
            self._client.model = self._resolved_model
            return

        requested = self._requested_model
        try:
            response = httpx.get(f"{self._client.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            payload = response.json()
            names = [str(item.get("name", "")) for item in payload.get("models", [])]
        except Exception:
            self._resolved_model = requested
            self._client.model = self._resolved_model
            return

        if requested in names:
            self._resolved_model = requested
            self._client.model = self._resolved_model
            return

        family = requested.split(":", 1)[0]
        family_matches = [name for name in names if name.startswith(f"{family}:")]
        if family_matches:
            self._resolved_model = family_matches[0]
            self._client.model = self._resolved_model
            return

        self._resolved_model = requested
        self._client.model = self._resolved_model

    @staticmethod
    def _extract_sections(raw: str) -> tuple[str, str]:
        patch = ""
        rationale = ""

        if "PATCH:" in raw:
            tail = raw.split("PATCH:", 1)[1]
            if "RATIONALE:" in tail:
                patch = tail.split("RATIONALE:", 1)[0].strip()
                rationale = tail.split("RATIONALE:", 1)[1].strip()
            else:
                patch = tail.strip()
        else:
            patch = raw.strip()

        return patch, rationale
