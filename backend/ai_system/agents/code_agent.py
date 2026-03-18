"""Code agent that proposes implementation-oriented patches."""

from __future__ import annotations

from ai_system.models import CandidateProposal, Subtask


class CodeAgent:
    agent_type = "code"

    def propose(self, subtask: Subtask) -> CandidateProposal:
        patch = (
            f"diff --git a/module.py b/module.py\n"
            f"+ # {subtask.title}\n"
            "+ # Introduce clearer branching and guard clauses\n"
            "+ optimized_path_enabled = True\n"
        )
        return CandidateProposal(
            agent_type=self.agent_type,
            patch=patch,
            rationale="Direct implementation patch for requested subtask.",
            performance_hint=0.72,
            maintainability_hint=0.64,
            simplicity_hint=0.57,
            risk_hint=0.24,
        )
