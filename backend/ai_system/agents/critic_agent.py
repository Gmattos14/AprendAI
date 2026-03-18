"""Critic agent that applies risk-focused patch proposals."""

from __future__ import annotations

from ai_system.models import CandidateProposal, Subtask


class CriticAgent:
    agent_type = "critic"

    def propose(self, subtask: Subtask) -> CandidateProposal:
        patch = (
            "diff --git a/module.py b/module.py\n"
            "+ # Add invariant checks and explicit failure handling\n"
            "+ if not preconditions_ok:\n"
            "+     raise ValueError('preconditions failed')\n"
        )
        return CandidateProposal(
            agent_type=self.agent_type,
            patch=patch,
            rationale=f"Risk-limiting patch for subtask: {subtask.title}",
            performance_hint=0.55,
            maintainability_hint=0.76,
            simplicity_hint=0.61,
            risk_hint=0.12,
        )
