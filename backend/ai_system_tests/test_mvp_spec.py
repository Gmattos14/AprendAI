"""Acceptance tests for the SPEC.md autonomous improvement MVP."""

from __future__ import annotations

import json

from ai_system.controller.governance import GovernanceConfig
from ai_system.controller.meta_controller import MetaController


def test_mvp_cycle_runs_end_to_end_and_persists_experiments(tmp_path) -> None:
    store_path = tmp_path / "experiments.jsonl"
    config = GovernanceConfig(
        max_tree_depth=3,
        max_branches=3,
        beam_width=2,
        max_iterations=50,
        max_runtime_seconds=180,
        seed=42,
    )

    controller = MetaController(
        config=config,
        experiment_store_path=store_path,
        use_ollama=False,
    )
    result = controller.run("melhorar performance do backend")

    assert result.task_id.startswith("task-")
    assert result.best_score > 0
    assert result.best_agent in {"code", "critic", "test", "refactor", "optimizer"}
    assert result.total_experiments > 0
    assert len(result.telemetry) > 0
    assert store_path.exists()

    lines = store_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == result.total_experiments

    sample = json.loads(lines[0])
    assert "experiment_id" in sample
    assert "metrics" in sample
    assert "score" in sample
    assert "status" in sample


def test_memory_prevents_repeating_same_patch_for_same_task(tmp_path) -> None:
    store_path = tmp_path / "experiments.jsonl"
    config = GovernanceConfig(max_iterations=80, max_runtime_seconds=180, seed=42)

    first_controller = MetaController(
        config=config,
        experiment_store_path=store_path,
        use_ollama=False,
    )
    first = first_controller.run("melhorar performance do backend")

    second_controller = MetaController(
        config=config,
        experiment_store_path=store_path,
        use_ollama=False,
    )
    second = second_controller.run("melhorar performance do backend")

    assert first.total_experiments > 0
    assert second.total_experiments == first.total_experiments
    assert second.best_score == 0.0
