"""Docker executor abstraction.

This MVP keeps execution local and deterministic, but preserves the contract
for a future real Docker backend.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ExecutionResult:
    success: bool
    build_ok: bool
    regression_ok: bool
    runtime_seconds: float
    notes: dict[str, object]


class DockerExecutor:
    """Contract-compatible executor for sandbox steps."""

    def run_pipeline(self, patch: str) -> ExecutionResult:
        """Simulate isolated execution checks for the MVP."""
        build_ok = "BUILD_FAIL" not in patch
        regression_ok = "REGRESSION" not in patch
        success = build_ok and regression_ok
        return ExecutionResult(
            success=success,
            build_ok=build_ok,
            regression_ok=regression_ok,
            runtime_seconds=0.05,
            notes={"executor": "mvp-local"},
        )
