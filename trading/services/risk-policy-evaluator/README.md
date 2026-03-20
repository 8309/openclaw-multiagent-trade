# risk-policy-evaluator

Offline risk policy evaluation only. This service must not connect to any real venue. It consumes a prepared replay run root, evaluates a bound `risk-envelope/v1`, and writes `risk-check-result.json`.

## Scope

- offline risk policy evaluation only
- no venue connectivity
- no paper-trading behavior
- no live credentials or network clients

## Interface

- `./services/risk-policy-evaluator/run.sh evaluate <run-root>`

## Current Output

- `risk-check-result.json`

The evaluator is fail-closed. It refuses run roots outside `services/replay-runner/runs/`, rejects missing `plan.json`, and exits non-zero when the risk policy result is `fail`.
