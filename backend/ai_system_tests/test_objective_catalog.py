"""Tests for objective profile matching in planner agent."""

from __future__ import annotations

from ai_system.agents.planner_agent import PlannerAgent


def test_planner_matches_security_objective_profile() -> None:
    planner = PlannerAgent()
    subtasks = planner.plan(task_id="task-demo", objective="melhorar security no backend")

    assert len(subtasks) == 3
    assert subtasks[1].title == "Harden security controls and sensitive paths"


def test_planner_keeps_default_core_when_no_profile_matches() -> None:
    planner = PlannerAgent()
    subtasks = planner.plan(task_id="task-demo", objective="ajustar algo muito especifico")

    assert len(subtasks) == 3
    assert subtasks[1].title == "Implement targeted code improvement"
