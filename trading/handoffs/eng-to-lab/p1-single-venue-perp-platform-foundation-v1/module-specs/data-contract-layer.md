# Data Contract Layer

Work ID: p1-single-venue-perp-platform-foundation-v1
Status: implemented

## Purpose

Provide the canonical Phase 1 market-data and replay-manifest contracts used by offline replay and repository validation.

## Implemented Artifacts

- `packages/data-contracts/catalog.json`
- `packages/data-contracts/contracts/perp-event-stream.v1.json`
- `packages/data-contracts/contracts/offline-replay-manifest.v1.json`

## Current Contract IDs

- `perp-event-stream/v1`
- `offline-replay-manifest/v1`

## Current Behavior

- `services/contract-validation/` validates the catalog, contract IDs, contract file paths, and required structural fields.
- `services/replay-runner/` requires manifest bindings for:
  - `contracts.catalog`
  - `contracts.market_data`
  - `contracts.replay_manifest`
- `services/replay-runner/` validates fixture input records against the `perp-event-stream/v1` contract before preparing a replay run.

## Boundaries

- Offline replay and validation only.
- No venue connectivity.
- No order placement.
- No live or paper-trading control.

## Verification

- `./services/contract-validation/run.sh check`
- `./services/replay-runner/run.sh validate-manifest ./fixtures/replay-runner/sample-run/manifest.json`
- `./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json`
