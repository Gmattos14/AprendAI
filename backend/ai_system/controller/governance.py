"""Governance limits and runtime safety controls."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(slots=True)
class GovernanceConfig:
    """Execution limits aligned with SPEC.md."""

    max_agents: int = 20
    max_tree_depth: int = 4
    max_branches: int = 3
    beam_width: int = 2
    max_iterations: int = 200
    max_runtime_seconds: int = 7200
    seed: int = 7


@dataclass(slots=True)
class GovernanceState:
    """Mutable governance counters for one controller run."""

    config: GovernanceConfig
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    iterations: int = 0
    active_agents: int = 0

    def elapsed_seconds(self) -> float:
        return (datetime.now(timezone.utc) - self.started_at).total_seconds()

    def register_iteration(self) -> None:
        self.iterations += 1
        if self.iterations > self.config.max_iterations:
            raise RuntimeError("max_iterations exceeded")
        if self.elapsed_seconds() > self.config.max_runtime_seconds:
            raise RuntimeError("max_runtime exceeded")

    def register_agents(self, count: int) -> None:
        self.active_agents = count
        if self.active_agents > self.config.max_agents:
            raise RuntimeError("max_agents exceeded")

    def guard_depth(self, depth: int) -> None:
        if depth > self.config.max_tree_depth:
            raise RuntimeError("max_tree_depth exceeded")

    def effective_search_limits(self) -> tuple[int, int]:
        """Allow adaptive reduction when runtime gets saturated."""
        if self.iterations > int(0.8 * self.config.max_iterations):
            return (1, 1)
        return (self.config.max_branches, self.config.beam_width)
