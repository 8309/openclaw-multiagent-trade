# Guardrail Tests

Guardrail tests validate that `services/replay-runner/`, `services/risk-policy-evaluator/`, and `services/execution-simulator/` fail closed on:
- unsafe manifests
- unsafe run roots
- run-root overwrite attempts without `--replace`
- risk policy rejection
- invalid execution transitions

Phase 3 guardrails extend this to:
- incomplete public historical coverage
- broken or stale public depth streams
- local-paper credential misuse
- backtest and paper-engine path guards
