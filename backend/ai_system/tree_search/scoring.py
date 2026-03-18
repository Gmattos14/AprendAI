"""Scoring rules and penalties for candidate ranking."""

from __future__ import annotations

from ai_system.models import ValidationMetrics


def compute_score(metrics: ValidationMetrics) -> float:
    """Compute the base score from the SPEC formula."""
    base = (
        0.4 * metrics.performance
        + 0.3 * metrics.test_success
        + 0.2 * metrics.maintainability
        + 0.1 * metrics.simplicity
    )

    penalty = 0.0
    if not metrics.build_ok:
        penalty += 0.5
    if not metrics.regression_ok:
        penalty += 0.4
    if metrics.test_success < 1.0:
        penalty += (1.0 - metrics.test_success) * 0.3

    return max(0.0, min(1.0, base - penalty))
