# Artifact Promotion

Work ID: `p2-offline-research-simulation-v1`
Packet: `artifact-promotion`

## Intent

Add a guarded host-side promotion path that can:

1. pull a successful offline run bundle from `codex-trade-vm`
2. copy only the approved run artifact set to host review storage
3. refuse promotion for failed or invalidated runs
4. refuse overwrite unless `--replace` is passed explicitly

The promotion path must not weaken the offline boundary and must not create a bidirectional sync workflow.

## Required Interface

- Host wrapper:
  - `codex-trade-runtime pull-runs <run-id> [--replace]`
- Host destination:
  - `artifacts/offline-runs/<run-id>/`

## Guardrails

- run id must be lowercase kebab-case
- only successful runs with `status.state == complete` are promotable
- only the approved run artifact set may be copied
- failed or invalidated runs must be rejected
- existing host destinations must be protected unless `--replace` is passed
- promotion must not push any host state back into `codex-trade-vm`

## Packet Boundary

Out of scope for this packet:

- new runtime behavior inside `codex-trade-vm`
- live or paper-trading artifact flows
- remote artifact mutation after promotion
