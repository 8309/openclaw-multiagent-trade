# Decision Target

platform-bootstrap

# Required Conditions

The builder output is acceptable only if all required paths below exist exactly at the repository root and each required file contains the stated purpose.

## Required Top-Level Directories

- `packages/`
- `services/`
- `docs/`
- `tests/`
- `.github/workflows/`
- `scripts/`

## Required Package Directories

- `packages/data-contracts/`
- `packages/research-contracts/`
- `packages/risk-policy-contracts/`
- `packages/deterministic-execution-contracts/`
- `packages/shared-bootstrap/`

## Required Service Directories

- `services/replay-runner/`
- `services/contract-validation/`

## Required Documentation Directories

- `docs/architecture/`
- `docs/boundaries/`
- `docs/contracts/`
- `docs/bootstrap/`
- `docs/review/`

## Required Test Directories

- `tests/contracts/`
- `tests/docs/`
- `tests/bootstrap/`

## Required Root Files

- `README.md`
- `.gitignore`
- `.editorconfig`
- `.env.example`
- `Makefile`

## Required Package Placeholder Files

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

## Required Service Placeholder Files

- `services/replay-runner/README.md`
- `services/replay-runner/src/.gitkeep`
- `services/contract-validation/README.md`
- `services/contract-validation/src/.gitkeep`

## Required Boundary And Architecture Documents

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

## Required Test Placeholder Files

- `tests/contracts/README.md`
- `tests/contracts/.gitkeep`
- `tests/docs/README.md`
- `tests/docs/.gitkeep`
- `tests/bootstrap/README.md`
- `tests/bootstrap/.gitkeep`

## Required CI Workflow Files

- `.github/workflows/lint.yml`
- `.github/workflows/format-check.yml`
- `.github/workflows/docs-check.yml`
- `.github/workflows/contract-validation.yml`

## Required Prohibited-Scope Statements

The following exact statements must appear in `docs/boundaries/prohibited-scope.md` and also in `README.md` under a clearly labeled "Phase 1 Prohibited Scope" section:

- `No live exchange credentials in repository files, examples, configs, or docs.`
- `No direct order placement.`
- `No real venue connectivity.`
- `No paper-trading control plane.`
- `No public infrastructure deployment.`
- `No discretionary LLM-controlled trading loop.`

## Required Boundary Rules

- `packages/deterministic-execution-contracts/` may contain interface definitions, state-machine documentation, schemas, and placeholders only; it must not contain venue adapters, network clients, runtime order handlers, strategy logic, or background workers.
- `packages/research-contracts/` may contain experiment and evaluation contracts only; it must not contain execution control code.
- `packages/risk-policy-contracts/` must define risk interfaces and policy boundaries separately from research and execution packages.
- `services/replay-runner/` may support offline replay only; it must not connect to any real venue.
- `services/contract-validation/` may validate schemas, docs, and repository boundaries only.

## Mandatory Phase 1 CI Jobs

The repository must define exactly these four workflow purposes, one per required workflow file:

- `lint.yml` runs repository lint checks only.
- `format-check.yml` runs formatting verification only.
- `docs-check.yml` validates required documentation presence and prohibited-scope statements.
- `contract-validation.yml` validates contract-file presence, naming-rule compliance, and boundary-document presence.

No workflow may include deployment, secret injection, exchange integration, live connectivity checks, paper-trading runtime checks, or public release automation.

## Naming Rules

The file `docs/contracts/naming-rules.md` must define and the repository must follow all of these rules:

- Package directory names use lowercase kebab-case.
- Contract package names must be exactly `data-contracts`, `research-contracts`, `risk-policy-contracts`, and `deterministic-execution-contracts`.
- Shared bootstrap package name must be exactly `shared-bootstrap`.
- Service directory names use lowercase kebab-case.
- Boundary document filenames use lowercase kebab-case.
- No directory or file name may contain `live`, `trading-engine`, `broker`, `exchange-adapter`, or venue-specific names.

## Mandatory Proof Artifacts

The builder output must include these proof artifacts under `docs/review/`:

- `docs/review/repo-tree.txt` showing the final scaffold tree.
- `docs/review/boundary-proof.md` mapping each required package/service to its allowed scope and prohibited scope.
- `docs/review/ci-proof.md` listing the four CI workflows and what each validates.
- `docs/review/deterministic-execution-proof.md` stating that deterministic execution remains interface-only and identifying the exact files reviewed.

## Mandatory Review Artifacts

- `docs/review/planner-review-artifacts.md` must list the files a planner reviews to confirm replayability, decomposition, and contract alignment.
- `docs/review/inspector-review-artifacts.md` must list the files an inspector reviews to confirm prohibited scope, objective boundaries, and acceptance completeness.
- Both review-artifact files must include a checklist with file paths, review purpose, and pass/fail criteria.

# Pass Fail Checks

- **Pass** if every required directory exists exactly as listed above; **fail** if any listed directory is missing, renamed, or merged.
- **Pass** if every required file exists exactly as listed above; **fail** if any listed file is missing, renamed, or replaced by an undocumented alternative.
- **Pass** if `README.md` and `docs/boundaries/prohibited-scope.md` both contain all six exact prohibited-scope statements; **fail** if any statement is absent or paraphrased beyond recognition.
- **Pass** if deterministic execution files are limited to interfaces, schemas, documentation, and placeholders; **fail** if any runtime execution logic, network client, adapter, or strategy code appears there.
- **Pass** if research contracts and execution contracts are separated into different packages with distinct READMEs; **fail** if their responsibilities are mixed.
- **Pass** if risk policy contracts are isolated in `packages/risk-policy-contracts/`; **fail** if risk rules are embedded only in research or execution docs.
- **Pass** if the four CI workflow files exist and only implement the allowed Phase 1 purposes; **fail** if any workflow includes deployment, secrets, venue connectivity, or trading runtime behavior.
- **Pass** if `docs/contracts/naming-rules.md` states all mandatory naming rules and the scaffold complies with them; **fail** if names diverge.
- **Pass** if all four proof artifacts exist under `docs/review/`; **fail** if any proof artifact is missing.
- **Pass** if `docs/review/planner-review-artifacts.md` and `docs/review/inspector-review-artifacts.md` each contain path-based review checklists with pass/fail criteria; **fail** if review expectations remain narrative only.
- **Pass** if `.env.example` contains only non-secret placeholder variables for local development and no live credentials; **fail** if any real secret, key, token, or exchange account field is included.
- **Pass** if `services/replay-runner/README.md` explicitly states offline replay only and no real venue connectivity; **fail** if live or paper-trading control is implied.

# Missing Or Weak Conditions

None.

# Builder Gate Questions

- Does the scaffold include every required directory and file path exactly as specified?
- Do `README.md` and `docs/boundaries/prohibited-scope.md` both contain all six exact prohibited-scope statements?
- Does any file under `packages/deterministic-execution-contracts/` contain runtime behavior instead of interface-only material?
- Are research, risk, execution, and shared bootstrap responsibilities separated into the exact required package paths?
- Do the four CI workflow files exist and avoid deployment, secrets, venue integration, and trading runtime checks?
- Does `docs/contracts/naming-rules.md` state the mandatory naming rules, and does the repo tree comply?
- Are all required proof artifacts present under `docs/review/`?
- Do the planner and inspector review-artifact files provide explicit path-based pass/fail checklists?
- Does `.env.example` remain non-secret and free of live exchange credential fields?
- Does `services/replay-runner/README.md` explicitly restrict the service to offline replay only?
