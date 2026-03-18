"""CLI runner for the SPEC autonomous improvement system."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
BACKEND_ROOT = CURRENT_FILE.parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from ai_system.controller.governance import GovernanceConfig
from ai_system.controller.meta_controller import MetaController
from ai_system.handoff.prd_writer import PrdInput, render_prd_markdown, write_prd_file
from ai_system.memory.experiment_store import ExperimentStore
from app.core.config import settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run ai_system improvement cycle")
    parser.add_argument("objective", help="High-level improvement objective")
    parser.add_argument(
        "--store",
        default=".ai_system/experiments.jsonl",
        help="Path to experiment JSONL store",
    )
    parser.add_argument(
        "--model",
        default=settings.OLLAMA_MODEL,
        help=f"Ollama model name (default: {settings.OLLAMA_MODEL})",
    )
    parser.add_argument(
        "--no-ollama",
        action="store_true",
        help="Disable Ollama agent and use heuristic agents only",
    )
    parser.add_argument(
        "--ollama-timeout",
        type=int,
        default=20,
        help="Timeout in seconds for each Ollama generation call",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show live events of what each agent is doing",
    )
    parser.add_argument(
        "--print-patches",
        action="store_true",
        help="Print patches generated for this task from the experiment store",
    )
    parser.add_argument(
        "--export-prd",
        action="store_true",
        help="Generate PRD handoff markdown for the best suggestion",
    )
    parser.add_argument(
        "--prd-path",
        default="",
        help="Optional output path for PRD markdown file",
    )
    return parser


def _event_logger(event: str, payload: dict[str, object]) -> None:
    print(f"[event] {event}: {json.dumps(payload, ensure_ascii=True)}")


def _print_task_patches(store_path: Path, task_id: str) -> None:
    if not store_path.exists():
        return

    lines = [line.strip() for line in store_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    records = [json.loads(line) for line in lines]
    task_rows = [row for row in records if row.get("task_id") == task_id]

    if not task_rows:
        print("No patches found for this task in the store.")
        return

    print("\n=== Patches for task ===")
    for index, row in enumerate(task_rows, start=1):
        patch = str(row.get("code_patch", "")).strip()
        preview = patch if len(patch) <= 900 else (patch[:900] + "\n...<truncated>...")
        print(
            f"\n[{index}] experiment_id={row.get('experiment_id')} agent={row.get('agent_type')} score={row.get('score')} status={row.get('status')}"
        )
        print(preview)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config = GovernanceConfig()
    controller = MetaController(
        config=config,
        experiment_store_path=Path(args.store),
        use_ollama=not args.no_ollama,
        ollama_model=args.model,
        ollama_timeout=args.ollama_timeout,
        event_callback=_event_logger if args.verbose else None,
    )
    result = controller.run(args.objective)

    payload = {
        "task_id": result.task_id,
        "objective": result.objective,
        "best_score": result.best_score,
        "best_agent": result.best_agent,
        "total_experiments": result.total_experiments,
        "stopped_reason": result.stopped_reason,
        "telemetry_count": len(result.telemetry),
    }
    print(json.dumps(payload, ensure_ascii=True, indent=2))
    if args.print_patches:
        _print_task_patches(Path(args.store), result.task_id)

    if args.export_prd:
        store = ExperimentStore(file_path=Path(args.store))
        best_record = store.get_best_record(result.task_id)
        prd = render_prd_markdown(
            PrdInput(
                task_id=result.task_id,
                objective=result.objective,
                best_agent=result.best_agent,
                best_score=result.best_score,
                total_experiments=result.total_experiments,
                stopped_reason=result.stopped_reason,
                best_record=best_record,
            )
        )
        prd_path = (
            Path(args.prd_path)
            if args.prd_path
            else Path(".ai_system/handoffs") / f"{result.task_id}.prd.md"
        )
        written = write_prd_file(prd_path, prd)
        print(f"PRD handoff generated at: {written}")


if __name__ == "__main__":
    main()
