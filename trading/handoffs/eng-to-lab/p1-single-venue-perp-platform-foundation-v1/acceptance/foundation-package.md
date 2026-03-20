# Foundation Package Acceptance

Work ID: p1-single-venue-perp-platform-foundation-v1
Status: implemented

## Purpose

Define completion criteria for the full Phase 1 engineering package after the platform bootstrap and contract-boundary slices are implemented.

## Acceptance Conditions

- All five Phase 1 component families exist as explicit package or service boundaries:
  - data contracts
  - research contracts
  - risk-policy contracts
  - deterministic-execution contracts
  - shared bootstrap
- `services/replay-runner/` remains offline-only and validates both data and research contract bindings.
- `services/contract-validation/` validates all Phase 1 contract packages and repository boundaries.
- No Phase 1 prohibited-scope statements are violated.
- `codex-trade-vm` verification still passes after synchronization.

## Evidence

- `packages/data-contracts/catalog.json`
- `packages/research-contracts/catalog.json`
- `packages/risk-policy-contracts/catalog.json`
- `packages/deterministic-execution-contracts/catalog.json`
- `services/replay-runner/runs/sample-run/plan.json`
- `services/replay-runner/runs/sample-run/evaluation-template.json`

## Pass Condition

Pass when repository validation, replay validation, replay preparation, and trade-VM verification all pass with the complete Phase 1 contract boundary set in place.
