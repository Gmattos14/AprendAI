"""Catalog of objective profiles used by the planner agent.

To add new objectives, append a new profile to OBJECTIVE_PROFILES with:
- keywords: words that identify the objective intent
- core_title: central subtask title
- core_success_criteria: central subtask success criteria
"""

from __future__ import annotations

from dataclasses import dataclass


BASE_TEMPLATES: list[tuple[str, str, str]] = [
    ("baseline", "Establish baseline tests and metrics", "All configured tests execute"),
    ("core", "Implement targeted code improvement", "Core quality metric improves"),
    ("guard", "Add regression and safety validation", "No regression in critical tests"),
]


@dataclass(frozen=True, slots=True)
class ObjectiveProfile:
    keywords: tuple[str, ...]
    core_title: str
    core_success_criteria: str


OBJECTIVE_PROFILES: list[ObjectiveProfile] = [
    ObjectiveProfile(
        keywords=("performance", "latency", "throughput", "speed"),
        core_title="Optimize hot paths and reduce runtime cost",
        core_success_criteria="Benchmark runtime improves over baseline",
    ),
    ObjectiveProfile(
        keywords=("maintain", "refactor", "complexity", "readability"),
        core_title="Refactor complex modules into clear abstractions",
        core_success_criteria="Complexity and duplication decrease",
    ),
    ObjectiveProfile(
        keywords=("test", "coverage", "reliability", "quality"),
        core_title="Strengthen test strategy and quality checks",
        core_success_criteria="Coverage and failure detection capability increase",
    ),
    ObjectiveProfile(
        keywords=("security", "secure", "vulnerability", "auth"),
        core_title="Harden security controls and sensitive paths",
        core_success_criteria="Critical security checks pass with reduced risk",
    ),
]
