"""Tree expansion and beam-pruning utilities."""

from __future__ import annotations

import uuid

from ai_system.tree_search.node import SearchNode


class TreeManager:
    """Small utility for node expansion and top-k pruning."""

    def new_root(self, task_id: str, subtask_id: str) -> SearchNode:
        return SearchNode(
            node_id=f"node-{uuid.uuid4().hex[:10]}",
            task_id=task_id,
            subtask_id=subtask_id,
            depth=0,
            parent_id=None,
            status="root",
        )

    def expand(self, parent: SearchNode, max_branches: int) -> list[SearchNode]:
        children: list[SearchNode] = []
        for _ in range(max_branches):
            children.append(
                SearchNode(
                    node_id=f"node-{uuid.uuid4().hex[:10]}",
                    task_id=parent.task_id,
                    subtask_id=parent.subtask_id,
                    depth=parent.depth + 1,
                    parent_id=parent.node_id,
                )
            )
        return children

    def select_top_k(self, nodes: list[SearchNode], beam_width: int) -> list[SearchNode]:
        ordered = sorted(nodes, key=lambda node: node.score, reverse=True)
        return ordered[:beam_width]
