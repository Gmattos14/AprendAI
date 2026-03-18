"""Node definitions for controlled search-tree exploration."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class SearchNode:
    """Represents one candidate branch in the search tree."""

    node_id: str
    task_id: str
    subtask_id: str
    depth: int
    parent_id: str | None
    score: float = 0.0
    status: str = "pending"
    metadata: dict[str, object] = field(default_factory=dict)
