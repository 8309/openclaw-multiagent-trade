# Execution Simulator

Work ID: `p2-offline-research-simulation-v1`
Packet: `execution-simulator`

## Intent

Add a dedicated fail-closed simulator for the deterministic execution boundary that can:

1. consume a prepared offline run root after risk has passed
2. validate the bound `execution-intent/v1` and `execution-state-machine/v1`
3. simulate the declared transition path without venue connectivity
4. write `execution-simulation-report.json`
5. reject the run before `evaluation-report.json` when the transition path is invalid

This packet must not introduce host artifact promotion yet.

## Required Interface

- CLI:
  - `./services/execution-simulator/run.sh simulate <run-root>`
- Make target:
  - `make execution-simulate`
- Host wrapper:
  - `codex-trade-runtime execution-simulate`

## Approved Artifact

The packet may write only this new artifact under the declared run root:

- `execution-simulation-report.json`

## Guardrails

- fail closed on run roots outside `services/replay-runner/runs/`
- fail closed on missing `plan.json`
- fail closed when `risk-check-result.json` is missing or not `pass`
- fail closed on invalid execution-state transition
- do not write `evaluation-report.json` when execution simulation fails
- no network access
- no venue adapters
- no paper-trading behavior

## Packet Boundary

Out of scope for this packet:

- host artifact promotion
- final Phase 2 verification hardening
