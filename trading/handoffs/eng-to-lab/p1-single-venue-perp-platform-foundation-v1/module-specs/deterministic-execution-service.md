# Deterministic Execution Service

Work ID: p1-single-venue-perp-platform-foundation-v1
Status: implemented

## Purpose

Define the deterministic execution boundary as interface-only Phase 1 contracts and state-machine documentation without introducing venue adapters or runtime order handling.

## Implemented Artifacts

- `packages/deterministic-execution-contracts/catalog.json`
- `packages/deterministic-execution-contracts/contracts/execution-intent.v1.json`
- `packages/deterministic-execution-contracts/contracts/execution-state-machine.v1.json`
- `docs/boundaries/deterministic-execution-boundary.md`

## Current Contract IDs

- `execution-intent/v1`
- `execution-state-machine/v1`

## Current Behavior

- `contract-validation` checks deterministic execution contract presence and structure.
- The package remains interface-only and is intentionally not consumed by any runtime service in Phase 1.

## Boundaries

- No venue adapters.
- No network clients.
- No order-routing workers.
- No strategy logic.

## Verification

- `./services/contract-validation/run.sh check`
