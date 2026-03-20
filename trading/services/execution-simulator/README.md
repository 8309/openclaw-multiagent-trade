# execution-simulator

Offline deterministic execution simulation only. This service must not connect to any real venue. It consumes a prepared replay run root after risk has passed, evaluates a bound `execution-intent/v1` against `execution-state-machine/v1`, and writes `execution-simulation-report.json`.

## Scope

- offline deterministic execution simulation only
- no venue connectivity
- no paper-trading behavior
- no live credentials or network clients

## Interface

- `./services/execution-simulator/run.sh simulate <run-root>`

## Current Output

- `execution-simulation-report.json`

The simulator is fail-closed. It refuses run roots outside `services/replay-runner/runs/`, rejects missing `plan.json`, requires a passing `risk-check-result.json`, and exits non-zero when the transition path violates the bound state machine.
