"""Sandbox validation orchestration for candidate proposals."""

from __future__ import annotations

import hashlib
import random

from ai_system.analysis.code_parser import CodeParser
from ai_system.execution.docker_executor import DockerExecutor
from ai_system.models import CandidateProposal, ValidationMetrics


class SandboxRunner:
    """Runs candidate validation in an isolated execution abstraction."""

    def __init__(self, seed: int = 7) -> None:
        self._seed = seed
        self._executor = DockerExecutor()
        self._parser = CodeParser()

    def validate(self, proposal: CandidateProposal) -> ValidationMetrics:
        """Validate one proposal and return normalized metrics."""
        pipeline = self._executor.run_pipeline(proposal.patch)
        complexity = self._parser.estimate_complexity(proposal.patch)

        seeded = random.Random(
            int(hashlib.sha1((proposal.patch + str(self._seed)).encode()).hexdigest()[:8], 16)
        )
        jitter = seeded.uniform(-0.04, 0.04)

        test_success = 0.0 if "FAIL_TEST" in proposal.patch else 1.0
        performance = min(1.0, max(0.0, proposal.performance_hint + jitter))
        maintainability = min(
            1.0,
            max(0.0, proposal.maintainability_hint - (0.3 * complexity)),
        )
        simplicity = min(1.0, max(0.0, proposal.simplicity_hint - (0.2 * complexity)))

        return ValidationMetrics(
            performance=performance,
            test_success=test_success,
            maintainability=maintainability,
            simplicity=simplicity,
            build_ok=pipeline.build_ok,
            regression_ok=pipeline.regression_ok,
            runtime_seconds=pipeline.runtime_seconds,
            notes={"complexity": complexity, **pipeline.notes},
        )
