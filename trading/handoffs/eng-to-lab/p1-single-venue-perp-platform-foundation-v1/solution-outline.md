# Summary

Phase 1 should establish the first reviewable platform slice for a single-venue perpetual futures research program. The goal is to turn the lab's direction into a concrete engineering foundation with explicit boundaries, stable contracts, measurable acceptance direction, and scaffold-ready structure. This slice is intentionally constrained to research and system design only: no live trading, no exchange credentials, no venue connectivity, no production deployment, and no paper-trading control plane.

The platform foundation should optimize for replayability, auditability, decomposition, and future promotion into later staged environments. It exists to remove strategy ambiguity before builders start scaffolding and to give downstream planners a stable system shape that will not need to be redesigned when the program expands.

# Component Map

1. **Data Contract Layer**
   - Defines canonical market-data schemas, replay dataset formats, and feature-ready dataset contracts.
   - Owns dataset versioning and reproducibility rules from day one.
   - Serves as the upstream contract for research, backtesting, and later deterministic services.

2. **Research and Backtest Boundary**
   - Defines repeatable experiment inputs, outputs, metadata, and evaluation artifacts.
   - Consumes canonical datasets rather than venue-specific raw formats.
   - Keeps hypothesis-testing logic separate from execution responsibilities.

3. **Risk Policy Contract**
   - Defines enforceable limits, invalidation rules, and policy-evaluation interfaces.
   - Keeps safety and trading constraints external to strategy prose and external to execution internals.
   - Creates an auditable review surface for future control enforcement.

4. **Deterministic Execution Service Boundary**
   - Defines a state-machine-oriented execution shape, control transitions, and order-intent handling contracts.
   - Exists in Phase 1 only as an interface and service boundary, not as live venue implementation.
   - Must remain isolated from LLM decision loops and research logic.

5. **Platform Bootstrap**
   - Defines repo structure, package boundaries, environment setup, CI skeleton, and contract-documentation locations.
   - Provides the scaffold shape that builders can extend without collapsing module separation.
   - Should preserve explicit expansion points for later staging and paper-trading phases without implementing them now.

# Sequencing

1. **Fix the minimum viable component map first**
   - Confirm the five component families as the baseline platform slice.
   - Prevent downstream spec work from reopening core architectural boundaries.

2. **Lock the data contract layer before other contracts**
   - Canonical data and replay formats should be fixed first because they anchor research, backtesting, and deterministic-service inputs.
   - This minimizes redesign across every downstream component.

3. **Define the research/backtest contract next**
   - Establish experiment input/output rules and artifact expectations.
   - Keep this boundary explicitly separate from deterministic execution control.

4. **Define the risk policy contract before execution-service scaffolding**
   - Externalize limits and invalidation rules before any execution boundary is shaped in detail.
   - This preserves clean safety enforcement later.

5. **Define the deterministic execution service boundary after risk and data contracts**
   - Specify the service shape, state transitions, and interface edges.
   - Keep scope limited to deterministic architecture, not venue connectivity or live order handling.

6. **Apply platform bootstrap scaffolding last, against fixed contracts**
   - Scaffold the repository, packages, and CI only after the key boundaries are stable.
   - A monorepo with clearly separated packages is the safest starting point because the work item already spans multiple contract families and review surfaces.

# Open Risks

- Research logic may be mixed with deterministic execution responsibilities if contract edges are left vague.
- Risk policy may be captured informally in prose instead of an enforceable interface.
- Replay dataset and experiment-output versioning may be underspecified at bootstrap time.
- Scaffold choices may accidentally imply live trading capability or paper-trading control scope that this phase excludes.
- Repo structure decisions made too early may constrain later clean separation across data, research, risk, and execution modules.
- Acceptance criteria may remain too soft for builders unless explicit readiness gates are defined before scaffolding starts.
- If interface documentation is incomplete, critical decisions may drift into prompts or implementation details instead of remaining auditable.

# Current Packet

platform-bootstrap
