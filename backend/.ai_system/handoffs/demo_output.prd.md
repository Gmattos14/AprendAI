# PRD - AI System Handoff

## 1. Context
- generated_at_utc: `2026-03-10T21:42:23.278257+00:00`
- task_id: `task-e48e0efd`
- objective: melhorar performance do backend
- source_system: `ai_system`

## 2. Goal
Implement the best available code-improvement suggestion without breaking existing behavior.

## 3. Non-Functional Guardrails (Do Not Break Codebase)
- Preserve backward compatibility for existing APIs and contracts.
- Apply changes incrementally and keep patch scope minimal.
- Require tests to pass before and after applying changes.
- Stop and rollback on any regression or build/runtime failure.
- Keep architecture conventions unchanged unless explicitly required.

## 4. Candidate Summary
- best_agent: `refactor`
- best_score: `0.7642`
- total_experiments: `3`
- stopped_reason: `converged`
- best_experiment_id: `exp-6958600c83`
- best_experiment_status: `success`

## 5. Proposed Patch (Suggested, Not Auto-Applied)
```diff
diff --git a/module.py b/module.py
+ # Extract helper to reduce nested conditionals
+ def _normalize_inputs(payload):
+     return payload
```

## 6. Validation Evidence
- best_metrics: `{'performance': 0.5705499876711548, 'test_success': 1.0, 'maintainability': 0.81, 'simplicity': 0.74, 'build_ok': True, 'regression_ok': True, 'runtime_seconds': 0.05, 'complexity': 0.0, 'executor': 'mvp-local'}`

## 7. Execution Plan for the Next Agent
1. Create a dedicated branch for the patch application.
2. Re-check current base revision and run baseline tests.
3. Apply patch in small commits by logical units.
4. Run unit/integration tests and quality checks.
5. Compare performance/quality metrics against baseline.
6. If any regression appears, revert the patch and document failure reason.
7. If stable, prepare final change summary and PR.

## 8. Safe Rollback Plan
- Revert the applied commit(s) if tests fail or runtime/build breaks.
- Restore previous known-good state and rerun baseline tests.
- Record incident in handoff log with root cause and failing checks.

## 9. Acceptance Criteria
- No regression in existing test suite.
- Build/runtime checks pass.
- Objective-related metric improves or remains neutral with better maintainability.
- Change is reviewable, documented, and reproducible.
