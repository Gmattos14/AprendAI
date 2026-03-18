"""Planner agent that decomposes high-level goals into subtasks."""

from __future__ import annotations

import hashlib

from ai_system.models import Subtask
from ai_system.objectives_catalog import BASE_TEMPLATES, OBJECTIVE_PROFILES


class PlannerAgent:
    """Heuristic planner for MVP decomposition."""

    def plan(self, task_id: str, objective: str) -> list[Subtask]:
        objective_norm = objective.strip().lower()

        templates = list(BASE_TEMPLATES)
        for profile in OBJECTIVE_PROFILES:
            if any(keyword in objective_norm for keyword in profile.keywords):
                templates[1] = (
                    "core",
                    profile.core_title,
                    profile.core_success_criteria,
                )
                break

        result: list[Subtask] = []
        for index, (suffix, title, criteria) in enumerate(templates, start=1):
            shard = hashlib.sha1(f"{task_id}:{suffix}".encode()).hexdigest()[:8]
            result.append(
                Subtask(
                    subtask_id=f"{task_id}-{shard}",
                    title=title,
                    priority=index,
                    risk=0.15 * index,
                    success_criteria=criteria,
                )
            )
        return result
