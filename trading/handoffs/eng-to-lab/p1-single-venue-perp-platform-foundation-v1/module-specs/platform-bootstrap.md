# Packet ID

platform-bootstrap

# Purpose

Define the Phase 1 platform bootstrap module spec for the single-venue perpetual futures research foundation so builders can create a reviewable repository skeleton, package and service boundaries, environment setup, CI hooks, and boundary documentation without implying live trading, paper-trading control, exchange connectivity, or production deployment.

# Inputs

- planner draft for `platform-bootstrap` describing intended scaffold scope and target builder expectations
- `solution-outline.md` defining the approved platform slice, component map, sequencing, risks, and current packet
- lab risk envelope defining hard limits, engineering guardrails, and failure conditions to avoid
- fixed Phase 1 component families for data contracts, research/backtest, risk policy, deterministic execution, and platform bootstrap
- acceptance-oriented engineering direction requiring explicit interfaces, replayability, and auditability

# Outputs

- proposed repository skeleton covering top-level packages, services, docs, tests, and contract locations
- package layout aligned to data contracts, research/backtest, risk policy, deterministic execution, and shared bootstrap concerns
- local environment and tooling bootstrap notes using reproducible, non-secret configuration patterns
- CI skeleton covering linting, formatting, documentation validation, and contract-oriented checks suitable for Phase 1
- placeholder and boundary documentation identifying architecture-only areas and prohibited live capability scope
- builder-ready scaffold guidance that preserves decomposition and does not reopen strategy-level ambiguity

# Invariants

- no live exchange credentials anywhere in scope
- no direct order placement, real venue connectivity, or public deployment paths
- no discretionary LLM-controlled trading loop implied by repo structure or scaffold outputs
- deterministic execution boundaries remain explicit and separate from research logic
- risk policy remains an external contract boundary, not buried inside prose, prompts, or execution internals
- scaffold choices optimize for replayability, auditability, and later clean decomposition over speed
- bootstrap artifacts must not imply paper-trading control-plane readiness or live venue adapter implementation
- all outputs remain reviewable by planner and inspector agents before deeper builder expansion

# Dependencies

- approved solution outline for the first platform slice
- fixed minimum viable component map across the five Phase 1 component families
- stable naming and ownership assumptions for canonical data and replay contracts
- agreement that deterministic execution is interface and architecture only in Phase 1
- acceptance definitions sufficient to keep builder scaffolding inside explicit guardrails

# Proposed Builder

platform-scaffolder

# Notes

- Treat this packet as boundary-preserving bootstrap work, not implementation of trading behavior.
- Prefer a layout that makes later module separation cheaper, even if initial packages are placeholders.
- Use contract-first docs and explicit seams where implementation is intentionally deferred.
- Any scaffold element suggesting credential handling, venue adapters, live order routing, or public deployment is out of scope.
- Preserve clear extension points for later staged and paper-trading evolution without implementing those capabilities now.
