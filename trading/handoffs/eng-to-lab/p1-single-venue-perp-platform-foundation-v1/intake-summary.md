# Summary

Engineering intake confirms a Phase 1 platform-foundation work item for a single-venue perpetual futures research program. The package must convert lab direction into a reviewable first slice with explicit boundaries, module contracts, acceptance rules, and scaffold targets while remaining strictly outside paper trading, live trading, exchange credentials, venue connectivity, and production deployment.

# Engineering Objective

Define the initial deterministic platform shape that cleanly separates data, research/backtesting, risk policy, and execution-service boundaries, then provide bootstrap-oriented scaffold guidance so builders can start without reopening strategy ambiguity.

# Selected Packet

platform-bootstrap

# Major Risks

- Research logic could bleed into deterministic execution control if boundaries are not fixed early.
- Risk policy could be buried in prose instead of specified as an external contract.
- Replayability, auditability, and versioning rules may be underspecified at bootstrap time.
- Scaffold decisions may accidentally imply live trading, venue connectivity, or paper-trading control-plane scope.
- Early repo and package structure may make later decomposition across data, backtest, risk, and execution costly.

# Next Actions

1. Fix the minimum viable component map for the first platform slice.
2. Confirm the first contract ordering, with data and risk boundaries prioritized before deeper scaffolding.
3. Define measurable acceptance criteria for bootstrap readiness before builder execution begins.
4. Produce the platform-bootstrap packet covering repo layout, environment setup, CI skeleton, and boundary documentation.
5. Preserve explicit extension points for later staged and paper-trading evolution without implementing them now.
