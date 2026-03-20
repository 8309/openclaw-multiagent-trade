# Research Runner Boundary

Work ID: p1-single-venue-perp-platform-foundation-v1
Status: implemented

## Purpose

Define the offline boundary between canonical market-data inputs, replay planning, research-run metadata, and evaluation-report outputs.

## Implemented Artifacts

- `packages/research-contracts/catalog.json`
- `packages/research-contracts/contracts/offline-research-run.v1.json`
- `packages/research-contracts/contracts/evaluation-report.v1.json`
- `services/replay-runner/`
- `fixtures/replay-runner/sample-run/manifest.json`

## Current Behavior

- Replay manifests now bind to:
  - `offline-research-run/v1`
  - `evaluation-report/v1`
- `services/replay-runner/` validates the `research` object in the manifest against the research-run contract.
- `prepare` writes:
  - `plan.json`
  - `status.json`
  - `evaluation-template.json`

## Boundaries

- Offline replay planning only.
- No execution control.
- No venue connectivity.
- No paper or live trading behavior.

## Verification

- `./services/replay-runner/run.sh validate-manifest ./fixtures/replay-runner/sample-run/manifest.json`
- `./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json`
