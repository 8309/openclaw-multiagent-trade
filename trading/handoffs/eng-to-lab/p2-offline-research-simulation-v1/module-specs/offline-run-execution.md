# Offline Run Execution

Work ID: `p2-offline-research-simulation-v1`
Packet: `offline-run-execution`

## Intent

Extend `services/replay-runner/` from a prepare-only tool into a strict offline execution path that can:

1. validate a replay manifest
2. prepare the run root
3. execute the offline run against local fixture data
4. write only approved run artifacts

This packet must not introduce risk evaluation or execution simulation services yet.

## Required Interface

- CLI:
  - `./services/replay-runner/run.sh execute <manifest>`
- Make target:
  - `make replay-runner-execute`
- Host wrapper:
  - `codex-trade-runtime replay-execute`

## Approved Artifacts

The packet may write only these artifacts under the declared run root:

- `plan.json`
- `status.json`
- `evaluation-template.json`
- `research-run.json`
- `evaluation-report.json`

## Guardrails

- fail closed on contract mismatch
- fail closed on missing input files
- fail closed on unsafe manifest paths
- fail closed on output paths outside `services/replay-runner/runs/`
- no network access
- no venue adapters
- no paper-trading behavior

## Packet Boundary

Out of scope for this packet:

- `risk-policy-evaluator`
- `execution-simulator`
- host artifact promotion
- final Phase 2 full-stack verification hardening
