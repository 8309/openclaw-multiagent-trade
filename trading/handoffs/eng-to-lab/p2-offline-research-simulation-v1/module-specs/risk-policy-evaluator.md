# Risk Policy Evaluator

Work ID: `p2-offline-research-simulation-v1`
Packet: `risk-policy-evaluator`

## Intent

Add a dedicated fail-closed evaluator for `risk-envelope/v1` that can:

1. consume a prepared offline run root
2. validate the bound risk contracts and risk payload
3. write `risk-check-result.json`
4. reject the run before `evaluation-report.json` when the policy is breached

This packet must not introduce execution simulation or host artifact promotion yet.

## Required Interface

- CLI:
  - `./services/risk-policy-evaluator/run.sh evaluate <run-root>`
- Make target:
  - `make risk-policy-evaluate`
- Host wrapper:
  - `codex-trade-runtime risk-evaluate`

## Approved Artifacts

The packet may write only this new artifact under the declared run root:

- `risk-check-result.json`

## Guardrails

- fail closed on run roots outside `services/replay-runner/runs/`
- fail closed on missing `plan.json`
- fail closed on malformed risk envelopes or observed values
- fail closed on risk-policy rejection
- do not write `evaluation-report.json` when risk fails
- no network access
- no venue adapters
- no paper-trading behavior

## Packet Boundary

Out of scope for this packet:

- `execution-simulator`
- host artifact promotion
- final Phase 2 verification hardening
