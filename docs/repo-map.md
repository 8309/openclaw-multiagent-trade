# Repo Map

## Root

- `README.md`
  - public entrypoint and project positioning
- `QUICKSTART.md`
  - shortest path for first external use
- `docs/`
  - cross-cutting repository docs
- `trading/`
  - contracts, services, fixtures, tests, and runtime logic
- `platform/`
  - public-safe control-plane blueprint and monitor-board example

## trading/

- `packages/`
  - contract packages and shared bootstrap definitions
- `services/`
  - replay, risk evaluation, execution simulation, historical sync, live capture, backtesting, and local paper trading
- `fixtures/`
  - curated sample inputs
- `tests/`
  - runtime, guardrail, docs, contract, and bootstrap checks
- `handoffs/`
  - formal lab/engineering coordination artifacts
- `docs/`
  - service and architecture docs

## platform/

- `README.md`
  - public-safe explanation of the platform layer
- `docs/`
  - architecture and workflow blueprint
- `subsystems/`
  - short intent docs for dev VM, trade VM, and lab/eng separation
- `monitor-board/`
  - static frontend assets for a host-side oversight board
- `scripts/`
  - reference backend scripts for monitor-board and capture auditing
