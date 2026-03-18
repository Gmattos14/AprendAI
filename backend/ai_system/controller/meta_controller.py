"""Meta-controller for autonomous iterative code-improvement search."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from ai_system.agents.code_agent import CodeAgent
from ai_system.agents.critic_agent import CriticAgent
from ai_system.agents.optimizer_agent import OptimizerAgent
from ai_system.agents.ollama_agent import OllamaAgent
from ai_system.agents.planner_agent import PlannerAgent
from ai_system.agents.refactor_agent import RefactorAgent
from ai_system.agents.test_agent import TestAgent
from ai_system.controller.governance import GovernanceConfig, GovernanceState
from ai_system.execution.sandbox_runner import SandboxRunner
from ai_system.memory.experiment_store import ExperimentStore
from ai_system.models import CandidateProposal, ExperimentRecord, IterationTelemetry, Subtask
from ai_system.tree_search.node import SearchNode
from ai_system.tree_search.scoring import compute_score
from ai_system.tree_search.tree_manager import TreeManager


@dataclass(slots=True)
class ControllerResult:
    """Final result object returned by one controller run."""

    task_id: str
    objective: str
    best_score: float
    best_agent: str
    total_experiments: int
    telemetry: list[IterationTelemetry]
    stopped_reason: str


class MetaController:
    """Coordinates planning, search, sandbox validation, and memory."""

    def __init__(
        self,
        config: GovernanceConfig | None = None,
        experiment_store_path: Path | None = None,
        use_ollama: bool = True,
        ollama_model: str = "qwen3.5:latest",
        ollama_timeout: int = 20,
        event_callback: Callable[[str, dict[str, object]], None] | None = None,
    ) -> None:
        self.config = config or GovernanceConfig()
        self.state = GovernanceState(config=self.config)
        self.tree = TreeManager()
        self.sandbox = SandboxRunner(seed=self.config.seed)

        store_path = experiment_store_path or Path(".ai_system/experiments.jsonl")
        self.store = ExperimentStore(file_path=store_path)
        self.event_callback = event_callback

        self.planner = PlannerAgent()
        self.agents = [
            CodeAgent(),
            CriticAgent(),
            TestAgent(),
            RefactorAgent(),
            OptimizerAgent(),
        ]
        if use_ollama:
            self.agents.append(OllamaAgent(model=ollama_model, timeout=ollama_timeout))

    def run(self, objective: str) -> ControllerResult:
        """Execute the end-to-end MVP cycle for a high-level objective."""
        task_id = self._build_task_id(objective)
        self._emit("run_started", {"task_id": task_id, "objective": objective})
        subtasks = self.planner.plan(task_id=task_id, objective=objective)
        self._emit("subtasks_planned", {"task_id": task_id, "count": len(subtasks)})
        self.state.register_agents(len(self.agents) + 1)

        best_score = 0.0
        best_agent = "none"
        telemetry: list[IterationTelemetry] = []
        stop_reason = "converged"

        try:
            for subtask in subtasks:
                self._emit(
                    "subtask_started",
                    {
                        "task_id": task_id,
                        "subtask_id": subtask.subtask_id,
                        "title": subtask.title,
                    },
                )
                sub_best, sub_agent, sub_telemetry = self._run_subtask(task_id, subtask)
                telemetry.extend(sub_telemetry)
                if sub_best > best_score:
                    best_score = sub_best
                    best_agent = sub_agent
        except RuntimeError as exc:
            stop_reason = str(exc)

        return ControllerResult(
            task_id=task_id,
            objective=objective,
            best_score=best_score,
            best_agent=best_agent,
            total_experiments=self.store.count(),
            telemetry=telemetry,
            stopped_reason=stop_reason,
        )

    def _run_subtask(
        self,
        task_id: str,
        subtask: Subtask,
    ) -> tuple[float, str, list[IterationTelemetry]]:
        root = self.tree.new_root(task_id=task_id, subtask_id=subtask.subtask_id)
        frontier = [root]

        best_score = 0.0
        best_agent = "none"
        telemetry: list[IterationTelemetry] = []

        while frontier:
            current = frontier.pop(0)
            self.state.guard_depth(current.depth)
            self.state.register_iteration()
            self._emit(
                "iteration_started",
                {
                    "iteration": self.state.iterations,
                    "node_id": current.node_id,
                    "depth": current.depth,
                },
            )

            max_branches, beam_width = self.state.effective_search_limits()
            proposals = self._generate_proposals(subtask, max_branches)
            children = self.tree.expand(current, max_branches)

            evaluated_children: list[SearchNode] = []
            for child, proposal in zip(children, proposals, strict=False):
                if self.store.find_similar(task_id=task_id, patch=proposal.patch):
                    child.status = "discarded"
                    self._emit(
                        "proposal_discarded",
                        {
                            "iteration": self.state.iterations,
                            "node_id": child.node_id,
                            "agent_type": proposal.agent_type,
                            "reason": "similar_patch",
                        },
                    )
                    telemetry.append(
                        IterationTelemetry(
                            iteration=self.state.iterations,
                            node_id=child.node_id,
                            depth=child.depth,
                            score=0.0,
                            elapsed_seconds=self.state.elapsed_seconds(),
                            agent_type=proposal.agent_type,
                            status="discarded",
                            pruned_reason="similar_patch",
                        )
                    )
                    continue

                metrics = self.sandbox.validate(proposal)
                score = compute_score(metrics)

                child.score = score
                child.status = "success" if score > 0 else "failed"
                child.metadata = {"agent_type": proposal.agent_type}
                self._emit(
                    "proposal_evaluated",
                    {
                        "iteration": self.state.iterations,
                        "node_id": child.node_id,
                        "agent_type": proposal.agent_type,
                        "score": round(score, 4),
                        "status": child.status,
                    },
                )

                status = "success" if score > 0 else "failed"
                self.store.append(
                    ExperimentRecord(
                        experiment_id=f"exp-{uuid.uuid4().hex[:10]}",
                        task_id=task_id,
                        node_id=child.node_id,
                        agent_type=proposal.agent_type,
                        code_patch=proposal.patch,
                        metrics={
                            "performance": metrics.performance,
                            "test_success": metrics.test_success,
                            "maintainability": metrics.maintainability,
                            "simplicity": metrics.simplicity,
                            "build_ok": metrics.build_ok,
                            "regression_ok": metrics.regression_ok,
                            "runtime_seconds": metrics.runtime_seconds,
                            **metrics.notes,
                        },
                        score=score,
                        status=status,
                    )
                )

                telemetry.append(
                    IterationTelemetry(
                        iteration=self.state.iterations,
                        node_id=child.node_id,
                        depth=child.depth,
                        score=score,
                        elapsed_seconds=self.state.elapsed_seconds(),
                        agent_type=proposal.agent_type,
                        status=child.status,
                    )
                )

                if score > best_score:
                    best_score = score
                    best_agent = proposal.agent_type

                if child.depth < self.config.max_tree_depth and score > 0:
                    evaluated_children.append(child)

            frontier = self.tree.select_top_k(evaluated_children, beam_width)

        return best_score, best_agent, telemetry

    def _generate_proposals(
        self,
        subtask: Subtask,
        max_branches: int,
    ) -> list[CandidateProposal]:
        proposals: list[CandidateProposal] = []
        for agent in self.agents:
            try:
                proposal = agent.propose(subtask)
            except Exception:
                proposal = None
            if proposal is not None:
                proposals.append(proposal)
        proposals.sort(key=lambda proposal: proposal.risk_hint)
        return proposals[:max_branches]

    @staticmethod
    def _build_task_id(objective: str) -> str:
        digest = hashlib.sha1(objective.encode()).hexdigest()[:8]
        return f"task-{digest}"

    def _emit(self, event: str, payload: dict[str, object]) -> None:
        if self.event_callback is not None:
            self.event_callback(event, payload)
