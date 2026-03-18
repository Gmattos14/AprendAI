"""Test agent that proposes validation-centric patches."""

from __future__ import annotations

from ai_system.models import CandidateProposal, Subtask


class TestAgent:
    agent_type = "test"

    def propose(self, subtask: Subtask) -> CandidateProposal:
        patch = (
            "diff --git a/tests/test_module.py b/tests/test_module.py\n"
            "+ def test_regression_guard():\n"
            "+     assert critical_path() is not None\n"
        )
        return CandidateProposal(
            agent_type=self.agent_type,
            patch=patch,
            rationale=f"Validation hardening for subtask: {subtask.title}",
            performance_hint=0.51,
            maintainability_hint=0.70,
            simplicity_hint=0.66,
            risk_hint=0.10,
        )
