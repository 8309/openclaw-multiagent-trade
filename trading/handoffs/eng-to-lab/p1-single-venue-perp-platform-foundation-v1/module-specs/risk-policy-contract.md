# Risk Policy Contract

Work ID: p1-single-venue-perp-platform-foundation-v1
Status: implemented

## Purpose

Define the enforceable Phase 1 risk envelope and result-contract surface while keeping policy concerns separate from research and execution implementation.

## Implemented Artifacts

- `packages/risk-policy-contracts/catalog.json`
- `packages/risk-policy-contracts/contracts/risk-envelope.v1.json`
- `packages/risk-policy-contracts/contracts/risk-check-result.v1.json`

## Current Contract IDs

- `risk-envelope/v1`
- `risk-check-result/v1`

## Current Behavior

- `contract-validation` checks the presence and structure of the risk envelope and risk result contracts.
- The risk layer is defined for future enforcement and review, but it is not embedded into replay-runner or execution runtime behavior in Phase 1.

## Boundaries

- Contract surface only.
- No live risk engine.
- No account connectivity.
- No implicit risk logic hidden in prompts or service internals.

## Verification

- `./services/contract-validation/run.sh check`
