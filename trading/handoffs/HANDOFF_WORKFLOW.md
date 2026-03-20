# Handoff Workflow

This document defines the standard operating procedure for moving work from the `lab` profile to the `eng` profile and back again.

## Scope

- Phase 1 only
- single-venue perpetual futures research and engineering
- no live trading
- no exchange credentials
- no direct profile-to-profile session dependency

## Directory Model

- `lab-to-eng/<work_id>/`
  - authored by `lab chief` with specialist support
  - represents a ready engineering intake package
- `eng-to-lab/<work_id>/`
  - owned by `eng-chief`
  - stores solution, spec, acceptance, scaffold, and status outputs

## Naming Rule

Use:

`p<phase>-<domain>-<scope>-v<revision>`

Examples:

- `p1-single-venue-perp-platform-foundation-v1`
- `p1-single-venue-perp-backtest-contracts-v1`
- `p2-paper-trading-control-plane-v1`

## Ownership Model

- `lab chief`
  - decides when a work item is mature enough to hand off
  - owns the `lab-to-eng/<work_id>/` input package
- `eng-chief`
  - performs intake
  - decides decomposition, sequencing, and final engineering readiness
- `solution-planner`
  - defines the top-level system decomposition
- `spec-planner`
  - writes task packets and interface specs
- `acceptance-inspector`
  - writes acceptance packs and completion rules
- `builder-gate-reviewer`
  - performs the hard automatic builder gate
  - can return `GO`, `RETURN_TO_SOLUTION`, `RETURN_TO_SPEC`, `RETURN_TO_ACCEPTANCE`, or `BLOCK`
  - owns `gate-decision.json` and `gate-review.md`
- builders
  - `backend-builder`
  - `data-builder`
  - `platform-scaffolder`

## Required Input Package

Each `lab-to-eng/<work_id>/` directory must contain:

- `intent.md`
- `strategy-context.md`
- `risk-envelope.md`
- `execution-intent.md`
- `open-questions.md`

The handoff is not ready until all five files exist and are written specifically for that work item.

## Required Output Package

Each `eng-to-lab/<work_id>/` directory must contain:

- `intake-summary.md`
- `solution-outline.md`
- `module-specs/`
- `acceptance/`
- `dispatch-log.md`
- `gate-review.md`
- `gate-decision.json`
- `scaffolds/`
- `status.md`

## Status Lifecycle

Track state in `eng-to-lab/<work_id>/status.md`.

Recommended states:

- `draft`
- `ready-for-eng-intake`
- `in-intake`
- `solution-planning`
- `specification`
- `acceptance-definition`
- `gate-review`
- `builder-approved`
- `blocked`
- `scaffolding`
- `returned-to-lab`
- `closed`

## Readiness Checklist

Before `lab chief` hands off to engineering:

- objective is specific
- market and strategy context are explicit
- risk constraints are written as hard boundaries
- execution intent is deterministic, not discretionary
- open questions are prioritized
- non-goals are explicit

Before builders start:

- `solution-planner` has produced a system outline
- `spec-planner` has produced a task packet
- `acceptance-inspector` has produced acceptance criteria
- `builder-gate-reviewer` has returned `GO`
- `eng-chief` agrees the work is build-ready

If `builder-gate-reviewer` returns `RETURN_*`, the orchestrator reroutes automatically.
If the same work item exceeds the reroute limit, the work item becomes `blocked` and requires `eng-chief` and `lab chief` review.

## Prompting Pattern

Start from the owning agent and reference the exact files, not just the directory.

### lab -> eng intake

```bash
openclaw --profile eng agent --agent eng-chief --message \
  "Read shared-program-root/handoffs/lab-to-eng/<work_id>/intent.md \
  shared-program-root/handoffs/lab-to-eng/<work_id>/strategy-context.md \
  shared-program-root/handoffs/lab-to-eng/<work_id>/risk-envelope.md \
  shared-program-root/handoffs/lab-to-eng/<work_id>/execution-intent.md \
  shared-program-root/handoffs/lab-to-eng/<work_id>/open-questions.md \
  and create the engineering intake summary."
```

### engineering decomposition

```bash
openclaw --profile eng agent --agent solution-planner --message \
  "Read the <work_id> handoff files and produce the top-level component map."

openclaw --profile eng agent --agent spec-planner --message \
  "Using the approved solution outline for <work_id>, draft the first task packet."

openclaw --profile eng agent --agent acceptance-inspector --message \
  "Define pass/fail acceptance criteria for the first task packet of <work_id>."
```

### automated orchestration

```bash
./openclaw-local/scripts/orchestrate_work_item.sh \
  --work-id p1-single-venue-perp-platform-foundation-v1 \
  --stage eng-autoplan \
  --packet platform-bootstrap
```

```bash
./openclaw-local/scripts/orchestrate_work_item.sh \
  --work-id p1-single-venue-perp-platform-foundation-v1 \
  --stage gate-and-dispatch \
  --packet platform-bootstrap
```

`eng-autoplan` runs intake, solution, spec, acceptance, gate review, and any allowed reroutes.
`gate-and-dispatch` starts from an already-published packet and re-runs only gate review plus downstream dispatch behavior.

## Practical Rule

If an agent must read a shared artifact, point it to the specific files under its workspace-local `shared-program-root` symlink instead of vaguely referring to the package directory.
