# Replay Fixtures

Replay fixtures are local-only, non-secret, and offline.

- Do not add venue credentials or live account identifiers.
- Do not add data that requires network refresh to reproduce a replay plan.
- Keep fixture paths relative so `services/replay-runner/` can validate them safely.
- Keep manifest contract bindings aligned with `packages/data-contracts/catalog.json`, `packages/research-contracts/catalog.json`, and `packages/risk-policy-contracts/catalog.json`.
- Keep execution bindings aligned with `packages/deterministic-execution-contracts/catalog.json`.
- `sample-run/` is the nominal execution fixture.
- `stress-run/` is the adverse-but-valid success fixture used for verification hardening.
- `risk-breach-run/` is the negative risk-policy enforcement fixture.
- `invalid-execution-run/` is the negative deterministic execution fixture.
- Negative fixtures should fail closed for one explicit reason only.
