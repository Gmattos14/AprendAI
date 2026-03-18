"""Lightweight code/patch analysis used for penalties and telemetry."""

from __future__ import annotations


class CodeParser:
    """Tree-sitter-ready façade with a minimal heuristic MVP implementation."""

    COMPLEXITY_TOKENS = ("if ", "for ", "while ", "try:", "except", " and ", " or ")

    def estimate_complexity(self, patch: str) -> float:
        """Return a bounded complexity estimate in [0, 1]."""
        if not patch.strip():
            return 0.0
        token_hits = sum(patch.count(token) for token in self.COMPLEXITY_TOKENS)
        normalized = min(1.0, token_hits / 20.0)
        return normalized
