# Risk Policy Boundary

Risk policy remains a separate contract surface under `packages/risk-policy-contracts/`. It must not be implied only by research or execution documentation.

Phase 1 reviewed files:
- `packages/risk-policy-contracts/catalog.json`
- `packages/risk-policy-contracts/contracts/risk-envelope.v1.json`
- `packages/risk-policy-contracts/contracts/risk-check-result.v1.json`

The risk package remains a standalone contract surface and is not embedded into replay-runner or deterministic execution runtime logic in Phase 1.
