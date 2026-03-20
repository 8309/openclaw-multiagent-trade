# Builder

platform-scaffolder

# Packet

platform-bootstrap

# Scope

Produce the Phase 1 platform bootstrap scaffold for the single-venue perpetual futures research foundation. The scaffold must create a reviewable repository skeleton, package and service boundaries, documentation locations, local bootstrap notes, CI workflow placeholders, and review artifacts that preserve the approved five-part component map: data contracts, research/backtest contracts, risk policy contracts, deterministic execution contracts, and shared bootstrap concerns. The scaffold is architecture-only and must not imply live trading, paper-trading control, venue connectivity, or deployment readiness.

# Planned Scaffold Outputs

- Repository-root directories: `packages/`, `services/`, `docs/`, `tests/`, `.github/workflows/`, and `scripts/`
- Package paths:
  - `packages/data-contracts/`
  - `packages/research-contracts/`
  - `packages/risk-policy-contracts/`
  - `packages/deterministic-execution-contracts/`
  - `packages/shared-bootstrap/`
- Service paths:
  - `services/replay-runner/`
  - `services/contract-validation/`
- Root files: `README.md`, `.gitignore`, `.editorconfig`, `.env.example`, and `Makefile`
- Package placeholder files:
  - `packages/data-contracts/README.md`
  - `packages/data-contracts/src/.gitkeep`
  - `packages/research-contracts/README.md`
  - `packages/research-contracts/src/.gitkeep`
  - `packages/risk-policy-contracts/README.md`
  - `packages/risk-policy-contracts/src/.gitkeep`
  - `packages/deterministic-execution-contracts/README.md`
  - `packages/deterministic-execution-contracts/src/.gitkeep`
  - `packages/shared-bootstrap/README.md`
  - `packages/shared-bootstrap/src/.gitkeep`
- Service placeholder files:
  - `services/replay-runner/README.md`
  - `services/replay-runner/src/.gitkeep`
  - `services/contract-validation/README.md`
  - `services/contract-validation/src/.gitkeep`
- Documentation files:
  - `docs/architecture/component-map.md`
  - `docs/architecture/repo-layout.md`
  - `docs/boundaries/prohibited-scope.md`
  - `docs/boundaries/deterministic-execution-boundary.md`
  - `docs/boundaries/research-vs-execution-separation.md`
  - `docs/boundaries/risk-policy-boundary.md`
  - `docs/contracts/naming-rules.md`
  - `docs/bootstrap/local-setup.md`
  - `docs/bootstrap/ci-scope.md`
  - `docs/review/planner-review-artifacts.md`
  - `docs/review/inspector-review-artifacts.md`
  - `docs/review/repo-tree.txt`
  - `docs/review/boundary-proof.md`
  - `docs/review/ci-proof.md`
  - `docs/review/deterministic-execution-proof.md`
- Test placeholders:
  - `tests/contracts/README.md`
  - `tests/contracts/.gitkeep`
  - `tests/docs/README.md`
  - `tests/docs/.gitkeep`
  - `tests/bootstrap/README.md`
  - `tests/bootstrap/.gitkeep`
- CI workflow files:
  - `.github/workflows/lint.yml`
  - `.github/workflows/format-check.yml`
  - `.github/workflows/docs-check.yml`
  - `.github/workflows/contract-validation.yml`

# Constraints

- Include the exact six prohibited-scope statements in both `README.md` under a `Phase 1 Prohibited Scope` section and `docs/boundaries/prohibited-scope.md`:
  - `No live exchange credentials in repository files, examples, configs, or docs.`
  - `No direct order placement.`
  - `No real venue connectivity.`
  - `No paper-trading control plane.`
  - `No public infrastructure deployment.`
  - `No discretionary LLM-controlled trading loop.`
- `packages/deterministic-execution-contracts/` is interface-only and may contain only interface definitions, state-machine documentation, schemas, and placeholders.
- `packages/deterministic-execution-contracts/` must not contain venue adapters, network clients, runtime order handlers, strategy logic, or background workers.
- `packages/research-contracts/` may contain experiment and evaluation contracts only and must not contain execution control code.
- `packages/risk-policy-contracts/` must keep risk interfaces separate from research and execution concerns.
- `services/replay-runner/` must be documented as offline replay only with no real venue connectivity.
- `services/contract-validation/` must validate schemas, docs, and repository boundaries only.
- CI workflows must be limited to lint, format verification, docs validation, and contract validation only.
- CI workflows must not include deployment, secret injection, exchange integration, live connectivity checks, paper-trading runtime checks, or release automation.
- Naming must follow lowercase kebab-case.
- Contract package names must be exactly `data-contracts`, `research-contracts`, `risk-policy-contracts`, `deterministic-execution-contracts`, and `shared-bootstrap`.
- No file or directory names may contain `live`, `trading-engine`, `broker`, `exchange-adapter`, or venue-specific names.

# Verification Notes

- Gate status is GO and the selected builder is `platform-scaffolder`.
- Acceptance is objective: all required directories and files must exist exactly as listed in `builder-readiness.md`.
- `README.md` and `docs/boundaries/prohibited-scope.md` must both contain all six exact prohibited-scope statements.
- Verify research, risk, deterministic execution, and shared bootstrap responsibilities remain separated into the required package paths.
- Verify `docs/contracts/naming-rules.md` states the mandatory naming rules and that the scaffold tree complies.
- Verify all four proof artifacts exist under `docs/review/`.
- Verify `docs/review/planner-review-artifacts.md` and `docs/review/inspector-review-artifacts.md` contain explicit path-based pass/fail checklists.
- Verify `.env.example` contains non-secret placeholders only.
- Verify `services/replay-runner/README.md` explicitly limits scope to offline replay only.
