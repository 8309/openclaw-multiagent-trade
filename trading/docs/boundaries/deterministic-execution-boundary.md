# Deterministic Execution Boundary

Phase 1 deterministic execution was interface-only. In Phase 2, deterministic execution remains offline-only and simulation-only.

Allowed:
- interface definitions
- schemas
- state-machine documentation
- placeholders
- contract files such as `execution-intent/v1` and `execution-state-machine/v1`
- offline deterministic execution simulation reports
- an offline-only execution simulator that consumes local run artifacts without venue connectivity

Disallowed:
- venue adapters
- network clients
- runtime order handlers
- strategy logic
- background workers
- live execution handlers

Reviewed Phase 1 files:
- `packages/deterministic-execution-contracts/catalog.json`
- `packages/deterministic-execution-contracts/contracts/execution-intent.v1.json`
- `packages/deterministic-execution-contracts/contracts/execution-state-machine.v1.json`
- `packages/deterministic-execution-contracts/contracts/execution-simulation-report.v1.json`
- `services/execution-simulator/README.md`
