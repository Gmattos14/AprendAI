"""Optimizer agent focused on runtime and throughput improvements."""

from __future__ import annotations

from ai_system.models import CandidateProposal, Subtask


class OptimizerAgent:
    agent_type = "optimizer"

    def propose(self, subtask: Subtask) -> CandidateProposal:
        patch = (
            "diff --git a/module.py b/module.py\n"
            "+ # Cache repeated calculations inside hot loop\n"
            "+ cache = {}\n"
            "+ if key in cache:\n"
            "+     return cache[key]\n"
        )
        return CandidateProposal(
            agent_type=self.agent_type,
            patch=patch,
            rationale=f"Performance-oriented patch for subtask: {subtask.title}",
            performance_hint=0.84,
            maintainability_hint=0.58,
            simplicity_hint=0.52,
            risk_hint=0.28,
        )
