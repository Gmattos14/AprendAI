"""Tests for PRD handoff artifact generation."""

from __future__ import annotations

from pathlib import Path

from ai_system.handoff.prd_writer import PrdInput, render_prd_markdown, write_prd_file


def test_render_prd_contains_required_sections() -> None:
    content = render_prd_markdown(
        PrdInput(
            task_id="task-abc123",
            objective="melhorar performance do backend",
            best_agent="refactor",
            best_score=0.81,
            total_experiments=5,
            stopped_reason="converged",
            best_record={
                "experiment_id": "exp-1",
                "status": "success",
                "metrics": {"performance": 0.9},
                "code_patch": "diff --git a/x b/x\n+ change",
            },
        )
    )

    assert "# PRD - AI System Handoff" in content
    assert "## 3. Non-Functional Guardrails (Do Not Break Codebase)" in content
    assert "## 7. Execution Plan for the Next Agent" in content
    assert "```diff" in content


def test_write_prd_file_persists_markdown(tmp_path: Path) -> None:
    target = tmp_path / "handoff.prd.md"
    written = write_prd_file(target, "# title")

    assert written == target
    assert target.exists()
    assert target.read_text(encoding="utf-8") == "# title"
