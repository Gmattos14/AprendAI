"""Generate PRD-style handoff documents from ai_system experiment outputs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(slots=True)
class PrdInput:
    task_id: str
    objective: str
    best_agent: str
    best_score: float
    total_experiments: int
    stopped_reason: str
    best_record: dict[str, object] | None


def render_prd_markdown(data: PrdInput) -> str:
    """Render a safe-execution PRD for another agent to implement."""
    now = datetime.now(timezone.utc).isoformat()

    if data.best_record is None:
        best_patch = "No successful patch available."
        best_metrics = "No metrics available."
        best_experiment_id = "N/A"
        best_status = "N/A"
    else:
        patch = str(data.best_record.get("code_patch", "")).strip()
        best_patch = patch if patch else "No patch text available."
        best_metrics = str(data.best_record.get("metrics", {}))
        best_experiment_id = str(data.best_record.get("experiment_id", "N/A"))
        best_status = str(data.best_record.get("status", "N/A"))

    return f"""# PRD - AI System Handoff\n\n## 1. Context\n- generated_at_utc: `{now}`\n- task_id: `{data.task_id}`\n- objective: {data.objective}\n- source_system: `ai_system`\n\n## 2. Goal\nImplement the best available code-improvement suggestion without breaking existing behavior.\n\n## 3. Non-Functional Guardrails (Do Not Break Codebase)\n- Preserve backward compatibility for existing APIs and contracts.\n- Apply changes incrementally and keep patch scope minimal.\n- Require tests to pass before and after applying changes.\n- Stop and rollback on any regression or build/runtime failure.\n- Keep architecture conventions unchanged unless explicitly required.\n\n## 4. Candidate Summary\n- best_agent: `{data.best_agent}`\n- best_score: `{data.best_score:.4f}`\n- total_experiments: `{data.total_experiments}`\n- stopped_reason: `{data.stopped_reason}`\n- best_experiment_id: `{best_experiment_id}`\n- best_experiment_status: `{best_status}`\n\n## 5. Proposed Patch (Suggested, Not Auto-Applied)\n```diff\n{best_patch}\n```\n\n## 6. Validation Evidence\n- best_metrics: `{best_metrics}`\n\n## 7. Execution Plan for the Next Agent\n1. Create a dedicated branch for the patch application.\n2. Re-check current base revision and run baseline tests.\n3. Apply patch in small commits by logical units.\n4. Run unit/integration tests and quality checks.\n5. Compare performance/quality metrics against baseline.\n6. If any regression appears, revert the patch and document failure reason.\n7. If stable, prepare final change summary and PR.\n\n## 8. Safe Rollback Plan\n- Revert the applied commit(s) if tests fail or runtime/build breaks.\n- Restore previous known-good state and rerun baseline tests.\n- Record incident in handoff log with root cause and failing checks.\n\n## 9. Acceptance Criteria\n- No regression in existing test suite.\n- Build/runtime checks pass.\n- Objective-related metric improves or remains neutral with better maintainability.\n- Change is reviewable, documented, and reproducible.\n"""


def write_prd_file(output_path: Path, content: str) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return output_path
