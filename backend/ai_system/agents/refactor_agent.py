"""Refactor agent that proposes structural simplification patches."""

from __future__ import annotations

from ai_system.models import CandidateProposal, Subtask


class RefactorAgent:
    agent_type = "refactor"

    def propose(self, subtask: Subtask) -> CandidateProposal:
        patch = (
            "diff --git a/module.py b/module.py\n"
            "+ # Extract helper to reduce nested conditionals\n"
            "+ def _normalize_inputs(payload):\n"
            "+     return payload\n"
        )
        return CandidateProposal(
            agent_type=self.agent_type,
            patch=patch,
            rationale=f"Complexity reduction for subtask: {subtask.title}",
            performance_hint=0.60,
            maintainability_hint=0.81,
            simplicity_hint=0.74,
            risk_hint=0.16,
        )
